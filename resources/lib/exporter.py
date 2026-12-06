"""STRM-Export-Logik (ohne Kodi-Abhaengigkeiten, daher testbar).

Laeuft ueber die Verzeichnisse eines Video-Plugins (hier SlyGuy Disney+) und schreibt fuer
jeden abspielbaren Eintrag (Route "play") eine .strm-Datei mit der Plugin-URL.

Ordnerstruktur (Kodi-Bibliothek):
  Movies/Titel (Jahr)/Titel (Jahr).strm
  Shows/Serie/Season 01/Serie - S01E02 - Titel.strm
"""
import re
from urllib.parse import parse_qs, parse_qsl, urlsplit

TAG_RE = re.compile(r"\[/?(?:B|I|UPPERCASE|LOWERCASE|CAPITALIZE|LIGHT|CR|COLOR[^\]]*)\]", re.I)
ILLEGAL_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
SPACES_RE = re.compile(r"\s+")

# Ordner, die nie durchlaufen werden (keine Inhalte bzw. Nebenwirkungen)
SKIP_DIR_ROUTES = {"extras", "suggested", "search", "bookmarks"}
PLAY_ROUTE = "play"


def clean_text(value):
    """Kodi-Formatierung ([B], [COLOR red] ...) entfernen."""
    return TAG_RE.sub("", value or "").strip()


def clean_name(value, default="Unbenannt"):
    """Dateisystem-taugliche Namen (Windows/Linux)."""
    name = ILLEGAL_RE.sub("", clean_text(value))
    name = SPACES_RE.sub(" ", name).strip(" .")
    return name or default


def _query(url):
    return parse_qs(urlsplit(url).query, keep_blank_values=True)


def route_of(url):
    return _query(url).get("_", [""])[0]


def has_page(url):
    return "page" in _query(url)


def level_key(url):
    """Identifiziert einen Ordner unabhaengig von der Seitennummer (Paginierung)."""
    p = urlsplit(url)
    q = sorted((k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k != "page")
    return (p.netloc, p.path, tuple(q))


def _int(value, default=-1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class Options:
    def __init__(self, recursive=True, max_depth=8, overwrite=False, max_items=20000):
        self.recursive = recursive
        self.max_depth = max_depth
        self.overwrite = overwrite
        self.max_items = max_items


class Exporter:
    """
    get_dir(url) -> Liste von Dicts (wie Kodi Files.GetDirectory: file, filetype, label,
                    title, showtitle, season, episode, year)
    fs           -> Objekt mit join(base, *parts), exists(path), write(path, text)
    progress(msg, new_count) -> False zum Abbrechen
    """

    def __init__(self, get_dir, fs, out_dir, options=None, progress=None):
        self.get_dir = get_dir
        self.fs = fs
        self.out_dir = out_dir
        self.opt = options or Options()
        self.progress = progress or (lambda msg, n: True)
        self.seen_dirs = set()
        self.seen_urls = set()
        self.cancelled = False
        self.errors = 0          # Ordner, die nicht gelesen werden konnten
        self.truncated = False   # Ordner wurden wegen Tiefe/Einstellungen nicht durchlaufen
        self.found = {}          # Zielpfad -> URL aller gefundenen abspielbaren Eintraege
        self.written = set()     # Zielpfade, die in diesem Lauf neu geschrieben wurden
        self.stats = {"movies": 0, "episodes": 0, "existing": 0, "skipped": 0}

    @property
    def complete(self):
        """True, wenn der Durchlauf alles gesehen hat (Voraussetzung fuer den Spiegel-Modus)."""
        return not (self.cancelled or self.errors or self.truncated)

    # ------------------------------------------------------------------ public
    def run(self, start_url, start_label=""):
        label = clean_text(start_label)
        show = label if route_of(start_url) == "show" else ""
        self._walk(start_url, 0, show, [label] if label else [])
        return self.stats

    # ----------------------------------------------------------------- walking
    def _walk(self, url, depth, show, trail):
        if self.cancelled or url in self.seen_dirs:
            return
        self.seen_dirs.add(url)

        written = self.stats["movies"] + self.stats["episodes"]
        if not self.progress(" / ".join(trail[-3:]) or url, written):
            self.cancelled = True
            return
        if written >= self.opt.max_items:
            self.cancelled = True
            return

        items = self.get_dir(url)
        if items is None:  # Lesefehler (nicht dasselbe wie ein leerer Ordner)
            self.errors += 1
            return
        for item in items:
            if self.cancelled:
                return
            target = item.get("file") or ""
            if not target.startswith("plugin://"):
                continue
            label = clean_text(item.get("label") or item.get("title") or "")

            if item.get("filetype") == "directory":
                route = route_of(target)
                if route in SKIP_DIR_ROUTES:
                    continue
                if not self.opt.recursive:
                    self.truncated = True
                    continue
                same_level = has_page(target) and level_key(target) == level_key(url)
                next_depth = depth if same_level else depth + 1
                if next_depth > self.opt.max_depth:
                    self.stats["skipped"] += 1
                    self.truncated = True
                    continue
                child_show = label if route == "show" else show
                child_trail = trail if same_level else trail + [label]
                self._walk(target, next_depth, child_show, child_trail)
            else:
                self._handle_file(item, target, label, show, trail)

    # ------------------------------------------------------------------- files
    def _handle_file(self, item, url, label, show, trail):
        query = _query(url)
        if route_of(url) != PLAY_ROUTE or "channel_id" in query:
            self.stats["skipped"] += 1  # Trailer, Live-Kanaele, Aktionen
            return
        if url in self.seen_urls:
            self.stats["skipped"] += 1  # Duplikat (z. B. in mehreren Reihen)
            return
        self.seen_urls.add(url)

        kind, path = self._target(item, label, show, trail)
        self.found.setdefault(path, url)
        if self.fs.exists(path) and not self.opt.overwrite:
            self.stats["existing"] += 1
            return
        self.fs.write(path, url + "\n")
        self.written.add(path)
        self.stats[kind] += 1

    def _target(self, item, label, show, trail):
        title = clean_name(item.get("title") or label)
        show_title = clean_text(item.get("showtitle") or "") or show
        episode = _int(item.get("episode"))
        year = _int(item.get("year"), 0)

        if show_title and episode > 0:
            season = _int(item.get("season"))
            if season < 0 or (season == 0 and self._season_from_trail(trail)):
                season = self._season_from_trail(trail) or 1
            s = clean_name(show_title)
            name = "%s - S%02dE%02d - %s.strm" % (s, season, episode, title)
            path = self.fs.join(self.out_dir, "Shows", s, "Season %02d" % season, name)
            return "episodes", path

        base = "%s (%d)" % (title, year) if year > 0 else title
        return "movies", self.fs.join(self.out_dir, "Movies", base, base + ".strm")

    @staticmethod
    def _season_from_trail(trail):
        for part in reversed(trail):
            m = re.search(r"(\d+)", part)
            if m:
                return int(m.group(1))
        return 0
