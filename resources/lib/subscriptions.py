"""Speichert die gemerkten Ordner (Abos), ihre Dateilisten und die letzte Auto-Aktualisierung."""
import json
import os


class Store:
    def __init__(self, path):
        self.path = path  # lokaler Pfad zur JSON-Datei

    # -------------------------------------------------------------- Datei
    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        data.setdefault("subs", [])
        data.setdefault("last_auto", 0)
        return data

    def _save(self, data):
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    # ---------------------------------------------------------------- Abos
    def subscriptions(self):
        return self._load()["subs"]

    def get(self, url):
        for sub in self._load()["subs"]:
            if sub["url"] == url:
                return sub
        return None

    def add(self, url, label, mirror=False):
        """True, wenn neu hinzugefuegt; False, wenn der Ordner schon ein Abo ist."""
        data = self._load()
        if any(s["url"] == url for s in data["subs"]):
            return False
        data["subs"].append({"url": url, "label": label, "last_run": 0, "last_new": 0,
                             "mirror": bool(mirror), "files": []})
        self._save(data)
        return True

    def update(self, url, **fields):
        data = self._load()
        for sub in data["subs"]:
            if sub["url"] == url:
                sub.update(fields)
        self._save(data)

    def remove(self, urls):
        data = self._load()
        urls = set(urls)
        data["subs"] = [s for s in data["subs"] if s["url"] not in urls]
        self._save(data)

    def owned_elsewhere(self, url):
        """Dateien, die einem anderen Abo als `url` gehoeren."""
        owned = set()
        for sub in self._load()["subs"]:
            if sub["url"] != url:
                owned.update(sub.get("files", []))
        return owned

    # ------------------------------------------------------- Auto-Zeitpunkt
    def last_auto(self):
        return self._load()["last_auto"]

    def set_last_auto(self, timestamp):
        data = self._load()
        data["last_auto"] = int(timestamp)
        self._save(data)
