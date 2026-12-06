# -*- coding: utf-8 -*-
"""Kodi-Anbindung: Export einzelner Ordner, Abos, Synchronisation, Verwaltung."""
import json
import sys
import time

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from . import mirror, schedule
from .exporter import SKIP_DIR_ROUTES, Exporter, Options, clean_text, route_of
from .subscriptions import Store

ADDON_ID = "context.slyguy.strmexport"
ROOT_URL = "plugin://slyguy.disney.plus/"
DEFAULT_OUT_DIR = "special://profile/DisneyPlus-Library/"
STARTUP_DELAY = 30  # Sekunden nach Kodi-Start bis zur ersten automatischen Aktualisierung
PROPS = ["title", "showtitle", "season", "episode", "year"]


def addon():
    return xbmcaddon.Addon(ADDON_ID)  # jedes Mal neu, damit Einstellungen aktuell sind


def L(string_id):
    return addon().getLocalizedString(string_id)


def log(msg):
    xbmc.log("[%s] %s" % (ADDON_ID, msg), xbmc.LOGINFO)


def get_store():
    folder = xbmcvfs.translatePath("special://profile/addon_data/%s/" % ADDON_ID)
    return Store(folder.rstrip("/\\") + "/subscriptions.json")


def get_dir(url):
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "Files.GetDirectory",
        "params": {"directory": url, "media": "video", "properties": PROPS},
    }
    response = json.loads(xbmc.executeJSONRPC(json.dumps(request)))
    if "error" in response:
        log("GetDirectory-Fehler bei %s: %s" % (url, response["error"]))
        return None
    return response.get("result", {}).get("files", [])


class KodiFS:
    """Dateizugriff ueber xbmcvfs (auch smb://, nfs:// usw.)."""

    @staticmethod
    def join(base, *parts):
        return "/".join([base.replace("\\", "/").rstrip("/")] + list(parts))

    @staticmethod
    def exists(path):
        return xbmcvfs.exists(path)

    @staticmethod
    def write(path, text):
        xbmcvfs.mkdirs(path.rsplit("/", 1)[0])
        handle = xbmcvfs.File(path, "w")
        try:
            handle.write(text)
        finally:
            handle.close()

    @staticmethod
    def read(path):
        if not xbmcvfs.exists(path):
            return None
        handle = xbmcvfs.File(path)
        try:
            return handle.read()
        finally:
            handle.close()

    @staticmethod
    def delete(path):
        return xbmcvfs.delete(path)

    @classmethod
    def remove_empty_dirs(cls, path):
        """Leere Ordner oberhalb einer geloeschten Datei entfernen (bis Movies/Shows/Other)."""
        folder = path.rsplit("/", 1)[0] if "/" in path else ""
        while folder and "/" in folder and folder.rsplit("/", 1)[1] not in ("Movies", "Shows", "Other"):
            dirs, files = xbmcvfs.listdir(folder)
            if dirs or files:
                break
            xbmcvfs.rmdir(folder)
            folder = folder.rsplit("/", 1)[0]


# ------------------------------------------------------------------ Oberflaeche
class ModalUI:
    """Fortschrittsdialog mit Abbrechen-Knopf und Zusammenfassung (manuelle Starts)."""

    def __init__(self):
        self.dialog = xbmcgui.DialogProgress()
        self.dialog.create(L(30001), "")

    def update(self, percent, text):
        self.dialog.update(percent, text)

    def cancelled(self):
        return self.dialog.iscanceled()

    def close(self):
        self.dialog.close()

    def summary(self, long_text, short_text):
        xbmcgui.Dialog().ok(L(30001), long_text)


class AutoUI:
    """Hintergrund-Fortschritt und/oder Benachrichtigung (automatische Starts).
    level: 0 = nichts, 1 = nur Zusammenfassung, 2 = Fortschritt + Zusammenfassung."""

    def __init__(self, level):
        self.level = level
        self.monitor = xbmc.Monitor()
        self.dialog = None
        if level >= 2:
            self.dialog = xbmcgui.DialogProgressBG()
            self.dialog.create(L(30001), "")

    def update(self, percent, text):
        if self.dialog:
            self.dialog.update(percent, L(30001), text.replace("\n", " - "))

    def cancelled(self):
        return self.monitor.abortRequested()  # Kodi wird beendet

    def close(self):
        if self.dialog:
            self.dialog.close()

    def summary(self, long_text, short_text):
        if self.level >= 1:
            xbmcgui.Dialog().notification(L(30001), short_text, xbmcgui.NOTIFICATION_INFO, 6000)


# ---------------------------------------------------------------------- Helfer
def get_output_dir():
    """Zielordner aus den Einstellungen, sonst der feste Standardpfad."""
    path = (addon().getSetting("output_dir") or "").strip()
    return path or DEFAULT_OUT_DIR


def choose_output_dir():
    """Zielordner per Ordner-Dialog waehlen und in den Einstellungen speichern."""
    cfg = addon()
    path = xbmcgui.Dialog().browse(3, L(30200), "files", "", False, True, get_output_dir())
    if path:
        cfg.setSetting("output_dir", path)
        xbmcgui.Dialog().notification(L(30001), L(30246) % path, xbmcgui.NOTIFICATION_INFO, 5000)


def make_options(overwrite):
    cfg = addon()
    return Options(
        recursive=cfg.getSettingBool("recursive"),
        max_depth=cfg.getSettingInt("max_depth"),
        overwrite=overwrite,
    )


def selected_folder():
    url = xbmc.getInfoLabel("ListItem.FolderPath") or xbmc.getInfoLabel("ListItem.FileNameAndPath")
    label = xbmc.getInfoLabel("ListItem.Label")
    try:
        item = sys.listitem
        url = url or item.getPath()
        label = label or item.getLabel()
    except AttributeError:
        pass
    return url, label


# ------------------------------------------------------------ Spiegel-Modus
def finish_sub(store, sub, exporter, new_count, manual):
    """Aktualisiert die Dateiliste des Abos; loescht im Spiegel-Modus verschwundene Dateien.
    Rueckgabe: (Zahl geloeschter Dateien, Text mit Sperrgrund oder None)"""
    url = sub["url"]
    current = store.get(url) or sub
    tracked = set(current.get("files", []))
    mirror_on = bool(current.get("mirror"))

    if mirror_on:
        tracked = mirror.adopt(exporter.found, exporter.written, tracked, KodiFS.read)
    else:
        tracked |= exporter.written

    deleted = 0
    reason = None
    if mirror_on:
        max_percent = addon().getSettingInt("mirror_max_percent")
        others = store.owned_elsewhere(url)
        result = mirror.plan(tracked, exporter.found, others, exporter.complete, max_percent)
        if manual and result["blocked"] in (mirror.EMPTY, mirror.TOO_MANY):
            question = L(30231) % (current["label"], _reason(result["blocked"], len(result["removed"]), len(tracked)), len(result["removed"]))
            if xbmcgui.Dialog().yesno(L(30001), question):
                result = mirror.plan(tracked, exporter.found, others, exporter.complete, max_percent, force=True)
        removed = result["removed"]
        if result["blocked"]:
            reason = _reason(result["blocked"], len(removed), len(tracked))
        else:
            for path in result["delete"]:
                if mirror.is_ours(KodiFS.read(path)):
                    if KodiFS.delete(path):
                        deleted += 1
                        KodiFS.remove_empty_dirs(path)
            tracked -= set(removed)  # geloescht oder fremder Besitz: nicht mehr verfolgt

    store.update(url, files=sorted(tracked), last_run=int(time.time()), last_new=new_count)
    return deleted, reason


def _reason(blocked, removed_count, tracked_count):
    if blocked == mirror.INCOMPLETE:
        return L(30230)
    if blocked == mirror.EMPTY:
        return L(30229)
    return L(30232) % (removed_count, tracked_count)


def refresh_library(new_total, deleted):
    cfg = addon()
    if deleted and cfg.getSettingBool("clean_library"):
        xbmc.executebuiltin("CleanLibrary(video,false)")
    if new_total and cfg.getSettingBool("update_library"):
        xbmc.executebuiltin("UpdateLibrary(video)")


# --------------------------------------------------------- Einzelner Ordner
def export_folder(subscribe=False):
    """Kontextmenue-Eintrag: markierten Ordner exportieren (optional als Abo merken)."""
    url, label = selected_folder()
    export(url, label, subscribe)


def export(url, label, subscribe=False):
    """Ordner `url` exportieren (optional als Abo merken)."""
    if not url.startswith("plugin://"):
        return
    out_dir = get_output_dir()

    cfg = addon()
    recursive = cfg.getSettingBool("recursive")
    if cfg.getSettingBool("confirm"):
        text = L(30201) % (label, out_dir, L(30208) if recursive else L(30209))
        if subscribe:
            text += "[CR]" + L(30226)
        if not xbmcgui.Dialog().yesno(L(30001), text):
            return

    store = get_store()
    mirror_on = False
    if subscribe and store.get(url) is None:
        mirror_on = xbmcgui.Dialog().yesno(L(30001), L(30238))

    ui = ModalUI()
    exporter = Exporter(get_dir, KodiFS, out_dir, make_options(cfg.getSettingBool("overwrite")), None)

    def progress(message, count):
        ui.update(min(99, count), (L(30202) % message) + "\n" + (L(30203) % (exporter.stats["movies"], exporter.stats["episodes"])))
        return not ui.cancelled()

    exporter.progress = progress
    try:
        stats = exporter.run(url, label)
    except Exception as exc:  # noqa: BLE001 - dem Nutzer anzeigen
        ui.close()
        log("Export fehlgeschlagen: %r" % exc)
        xbmcgui.Dialog().ok(L(30001), L(30207) % exc)
        return
    ui.close()

    new_total = stats["movies"] + stats["episodes"]
    if exporter.cancelled:
        text = L(30205) % (stats["movies"], stats["episodes"])
    elif new_total == 0 and stats["existing"] == 0:
        text = L(30206)
    else:
        text = L(30204) % (stats["movies"], stats["episodes"], stats["existing"], stats["skipped"], out_dir)

    deleted = 0
    if subscribe:
        added = store.add(url, label, mirror=mirror_on)
        sub = store.get(url)
        deleted, reason = finish_sub(store, sub, exporter, new_total, manual=True)
        text += "[CR][CR]" + (L(30212) % label if added else L(30213))
        if deleted:
            text += "[CR]" + (L(30228) % deleted)
        if reason:
            text += "[CR]" + (L(30233) % (label, reason))
    xbmcgui.Dialog().ok(L(30001), text)
    refresh_library(new_total, deleted)


# ------------------------------------------------------------- Alle Abos
def sync_all(mode="manual"):
    """Aktualisiert alle Abos. mode: "manual" (Dialog mit Abbrechen) oder "auto" (Hintergrund)."""
    store = get_store()
    subs = store.subscriptions()
    manual = mode == "manual"
    level = 2 if manual else addon().getSettingInt("auto_notify")

    if not subs:
        if manual:
            xbmcgui.Dialog().ok(L(30001), L(30214))
        return None

    out_dir = get_output_dir()

    ui = ModalUI() if manual else AutoUI(level)
    totals = {"movies": 0, "episodes": 0, "existing": 0, "skipped": 0, "deleted": 0}
    warnings = []
    cancelled = False
    options = make_options(overwrite=False)  # Auto-Update ueberschreibt nie

    try:
        for index, sub in enumerate(subs, 1):
            prefix = L(30211) % (index, len(subs), sub["label"])
            percent = int((index - 1) * 100 / len(subs))
            exporter = Exporter(get_dir, KodiFS, out_dir, options, None)

            def progress(message, count, prefix=prefix, percent=percent, exporter=exporter):
                done = totals["movies"] + exporter.stats["movies"], totals["episodes"] + exporter.stats["episodes"]
                ui.update(percent, prefix + "\n" + message + "\n" + (L(30203) % done))
                return not ui.cancelled()

            exporter.progress = progress
            stats = exporter.run(sub["url"], sub["label"])
            for key in ("movies", "episodes", "existing", "skipped"):
                totals[key] += stats[key]
            deleted, reason = finish_sub(store, sub, exporter, stats["movies"] + stats["episodes"], manual)
            totals["deleted"] += deleted
            if reason:
                warnings.append(L(30233) % (sub["label"], reason))
            if exporter.cancelled:
                cancelled = True
                break
    except Exception as exc:  # noqa: BLE001
        log("Synchronisation fehlgeschlagen: %r" % exc)
        ui.close()
        if manual:
            xbmcgui.Dialog().ok(L(30001), L(30207) % exc)
        return None
    ui.close()

    new_total = totals["movies"] + totals["episodes"]
    if not cancelled:
        store.set_last_auto(time.time())
    long_text = L(30217) % (len(subs), totals["movies"], totals["episodes"], totals["existing"])
    short_text = (L(30215) % (totals["movies"], totals["episodes"])) if new_total else L(30216)
    if totals["deleted"]:
        long_text += "[CR]" + (L(30228) % totals["deleted"])
        short_text += ", " + (L(30227) % totals["deleted"])
    if warnings and manual:
        long_text += "[CR][CR]" + "[CR]".join(warnings)
    ui.summary(long_text, short_text)
    if warnings and not manual and level >= 1:
        for warning in warnings:
            xbmcgui.Dialog().notification(L(30001), warning, xbmcgui.NOTIFICATION_WARNING, 8000)

    refresh_library(new_total, totals["deleted"])
    return totals


# ------------------------------------------------------------- Verwaltung
def manage():
    store = get_store()
    first = True
    while True:
        subs = store.subscriptions()
        if not subs:
            if first:
                xbmcgui.Dialog().ok(L(30001), L(30214))
            return
        first = False

        def when(sub):
            if not sub.get("last_run"):
                return L(30221)
            return time.strftime("%Y-%m-%d %H:%M", time.localtime(sub["last_run"]))

        labels = [(L(30219) % (s["label"], when(s), s.get("last_new", 0))) + (L(30237) if s.get("mirror") else "") for s in subs]
        index = xbmcgui.Dialog().select(L(30218), labels)
        if index < 0:
            return
        sub = subs[index]
        mirror_on = bool(sub.get("mirror"))
        options = [L(30234) % (L(30235) if mirror_on else L(30236)), L(30239), L(30240)]
        choice = xbmcgui.Dialog().select(sub["label"], options)
        if choice == 0:
            store.update(sub["url"], mirror=not mirror_on)
        elif choice == 1 and xbmcgui.Dialog().yesno(L(30001), L(30220) % 1):
            store.remove([sub["url"]])


def browse():
    """Disney+ ueber GetDirectory durchsuchen und Ordner exportieren (ohne Kontextmenue)."""
    stack = [(ROOT_URL, "Disney+")]
    while stack:
        url, label = stack[-1]
        items = get_dir(url)
        if items is None:
            xbmcgui.Dialog().ok(L(30001), L(30245))
            stack.pop()
            continue
        folders = [it for it in items
                   if it.get("filetype") == "directory" and (it.get("file") or "").startswith("plugin://")
                   and route_of(it["file"]) not in SKIP_DIR_ROUTES]
        entries, actions = [], []
        if len(stack) > 1:
            entries += [L(30244), L(30242), L(30243)]
            actions += [("back", None), ("export", False), ("export", True)]
        for item in folders:
            entries.append(clean_text(item.get("label") or item.get("title") or "?"))
            actions.append(("open", item))
        title = " / ".join(clean_text(name) for _, name in stack)
        index = xbmcgui.Dialog().select(title, entries)
        if index < 0:
            stack.pop()  # Zurueck-Taste: eine Ebene hoch, auf oberster Ebene beenden
            continue
        action, payload = actions[index]
        if action == "back":
            stack.pop()
        elif action == "export":
            export(url, label, subscribe=payload)
        else:
            stack.append((payload["file"], payload.get("label") or payload.get("title") or "?"))


def main_menu():
    choice = xbmcgui.Dialog().select(L(30001), [L(30241), L(30222), L(30223), L(30118), L(30224)])
    if choice == 0:
        browse()
    elif choice == 1:
        sync_all("manual")
    elif choice == 2:
        manage()
    elif choice == 3:
        choose_output_dir()
    elif choice == 4:
        addon().openSettings()


# ----------------------------------------------------------------- Service
def run_service():
    log("Service gestartet (Version %s)" % addon().getAddonInfo("version"))
    monitor = xbmc.Monitor()
    if monitor.waitForAbort(STARTUP_DELAY):  # Kodi kurz hochfahren lassen
        return
    start_pending = True
    while not monitor.abortRequested():
        mode = addon().getSettingInt("auto_update")
        store = get_store()
        if store.subscriptions() and schedule.is_due(mode, time.time(), store.last_auto(), start_pending):
            if xbmc.Player().isPlaying():
                log("Auto-Update verschoben: Wiedergabe laeuft")
            else:
                log("Auto-Update startet (Modus %d)" % mode)
                start_pending = False
                try:
                    sync_all("auto")
                except Exception as exc:  # noqa: BLE001 - Service darf nie abstuerzen
                    log("Auto-Update fehlgeschlagen: %r" % exc)
        elif mode != schedule.ON_START:
            start_pending = False
        if monitor.waitForAbort(600):
            break
