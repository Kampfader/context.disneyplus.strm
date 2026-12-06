# STRM Sync Disney+

🇬🇧 [English](#english) · 🇩🇪 [Deutsch](#deutsch)

---

<a id="english"></a>
## 🇬🇧 English

A Kodi context-menu and background service add-on that exports movies and TV shows from the Disney+ Kodi add-on (`slyguy.disney.plus`) as `.strm` files and keeps them synchronized with your local Kodi video library.

### Features

- **Context Menu Integration (`Sync as STRM`):** Available directly on items inside the Disney+ add-on — choose between a **one-time export** or a **persistent subscription**.
- **Clean Kodi Library Structure:** Automatically organizes exported files into separate `Movies/` and `Shows/` folders (including `Season XX` subfolders) so Kodi scrapers reliably match metadata, posters, and fanart.
- **Subscriptions & Automatic Updates:** Subscribed watchlists, folders, and individual TV shows can be checked automatically for new episodes and movies (at Kodi startup, every 6/12/24 hours, or weekly).
- **Mirror Mode:** Optionally removes `.strm` files for titles no longer present in a subscribed list — protected by a configurable safety threshold against accidental mass deletion.
- **Dedicated Management UI under `Add-ons` / `Programs`:** Browse lists, trigger manual syncs, toggle mirror mode, and unsubscribe (with an optional prompt to delete the associated `.strm` files).
- **Automatic Kodi Library Sync:** Triggers Kodi video library updates and cleanups automatically after exporting or deleting files.

### Requirements

- **Kodi 20 (Nexus) or Kodi 21 (Omega)** (Python 3)
- Installed and configured **Disney+ add-on (`slyguy.disney.plus`)** from the SlyGuy repository with an active Disney+ account

### Installation & Setup

1. Download the latest add-on `.zip` file from **[Releases](https://github.com/<your-username>/<your-repository>/releases)**.
2. In Kodi, enable **Settings → System → Add-ons → Unknown sources**, then install via **Add-ons → Install from zip file** (`<context.disney.plus.strm-x.x.x.zip>`).
3. Open **Configure** on **STRM Sync Disney+** and set your output folder under **General → Change output folder...** (default: `<special://profile/DisneyPlus-Library>`).
4. Add both generated subfolders (**`Movies`** and **`Shows`**) via **Media → Library → Videos → Files → Add videos...** and assign the corresponding **Movies** and **TV shows** scrapers.

### Generated Folder Structure

~~~text
<output-folder>/
├── Movies/
│   └── Movie Title (Year)/
│       └── Movie Title (Year).strm
└── Shows/
    └── Show Title/
        └── Season 01/
            └── Show Title - S01E01 - Episode Title.strm
~~~

### Settings Overview

| Category | Setting | Description |
| :--- | :--- | :--- |
| **General** | Change output folder... / Output folder | Destination path for `Movies/` and `Shows/` (local or network share such as `smb://`). |
| **General** | Overwrite existing `.strm` files | Overwrites existing files during a single export. |
| **General** | Update video library after export | Automatically scans the Kodi video library after adding new entries. |
| **General** | Ask for confirmation before exporting folders | Shows a confirmation prompt before exporting a folder or list. |
| **Subscriptions & Updates** | Automatic update of subscriptions | Background sync interval (`Off`, `At Kodi start`, `Every 6/12 hours`, `Daily`, `Weekly`). |
| **Subscriptions & Updates** | Messages during automatic update | Controls progress bar and summary notification visibility. |
| **Subscriptions & Updates** | Mirror mode safety (%) | Maximum share of tracked files allowed to be deleted in a single sync run. |
| **Subscriptions & Updates** | Clean video library | Cleans orphaned entries from the Kodi database after `.strm` files are deleted. |

### Disclaimer & License

Unofficial community add-on, not affiliated with The Walt Disney Company. No video files are downloaded or hosted; only `.strm` links for `slyguy.disney.plus` are created. Licensed under the [MIT License](LICENSE).

---

<a id="deutsch"></a>
## 🇩🇪 Deutsch

Ein Kodi-Kontextmenü- und Service-Add-on, das Filme und Serien aus dem Disney+ Kodi-Add-on (`slyguy.disney.plus`) als `.strm`-Dateien exportiert und automatisch mit deiner lokalen Kodi-Videobibliothek synchronisiert.

### Funktionen

- **Kontextmenü-Integration (`Als STRM synchronisieren`):** Direkt auf Einträgen im Disney+-Add-on verfügbar – wahlweise als **einmaliger Export** oder als **dauerhaftes Abo**.
- **Saubere Kodi-Bibliotheksstruktur:** Legt automatisch getrennte Unterordner für `Movies/` und `Shows/` inklusive Staffelordnern an, damit Kodi-Scraper Metadaten, Cover und Fanart zuverlässig zuordnen.
- **Abonnements & automatische Updates:** Abonnierte Listen/Watchlists und einzelne Serien werden auf Wunsch automatisch auf neue Folgen und Filme geprüft (beim Kodi-Start, alle 6/12/24 Stunden oder wöchentlich).
- **Spiegel-Modus (Mirror Mode):** Entfernt auf Wunsch automatisch `.strm`-Dateien von Titeln, die nicht mehr in der abonnierten Liste enthalten sind – inklusive konfigurierbarer Sicherheitsgrenze gegen versehentliches Löschen.
- **Eigene Verwaltung unter `Programme`:** Übersichtliche Oberfläche zum Durchsuchen, manuellen Aktualisieren, Umschalten des Spiegel-Modus und Entfernen von Abos (inklusive optionalem Löschen der zugehörigen `.strm`-Dateien).
- **Kodi-Bibliotheksabgleich:** Aktualisiert und bereinigt die Kodi-Videobibliothek nach dem Export oder Löschen auf Wunsch automatisch.

### Voraussetzungen

- **Kodi 20 (Nexus) oder Kodi 21 (Omega)** (Python 3)
- Installiertes und eingerichtetes **Disney+ Add-on (`slyguy.disney.plus`)** aus dem SlyGuy-Repository sowie ein aktives Disney+-Konto

### Installation & Einrichtung

1. Lade die aktuelle `.zip`-Datei unter **[Releases](https://github.com/<your-username>/<your-repository>/releases)** herunter.
2. Aktiviere in Kodi **Einstellungen → System → Add-ons → Unbekannte Quellen** und installiere das Add-on über **Add-ons → Aus ZIP-Datei installieren** (`<context.disney.plus.strm-x.x.x.zip>`).
3. Öffne **Konfigurieren** bei **STRM Sync Disney+** und wähle unter **Allgemein → Zielordner ändern ...** den Speicherort (Standard: `<special://profile/DisneyPlus-Library>`).
4. Binde die beiden erzeugten Unterordner (**`Movies`** und **`Shows`**) unter **Medien → Bibliothek → Videos → Dateien → Videos hinzufügen...** mit dem jeweiligen Scraper (**Filme** bzw. **Serien**) ein.

### Erzeugte Ordnerstruktur

~~~text
<Zielordner>/
├── Movies/
│   └── Filmname (Jahr)/
│       └── Filmname (Jahr).strm
└── Shows/
    └── Serienname/
        └── Season 01/
            └── Serienname - S01E01 - Episodentitel.strm
~~~

### Einstellungen im Überblick

| Kategorie | Einstellung | Beschreibung |
| :--- | :--- | :--- |
| **Allgemein** | Zielordner ändern ... / Zielordner | Speicherpfad für `Movies/` und `Shows/` (lokal oder Netzwerkpfad wie `smb://`). |
| **Allgemein** | Vorhandene `.strm`-Dateien überschreiben | Überschreibt bestehende Dateien beim Einzel-Export. |
| **Allgemein** | Videobibliothek nach dem Export aktualisieren | Startet automatisch einen Kodi-Bibliotheksscan nach neuen Einträgen. |
| **Allgemein** | Vor dem Export von Ordnern nachfragen | Zeigt vor dem Export eine Sicherheitsabfrage an. |
| **Abos & Updates** | Automatische Aktualisierung der Abos | Intervall für Hintergrund-Sync (`Aus`, `Beim Kodi-Start`, `Alle 6/12 Std.`, `Täglich`, `Wöchentlich`). |
| **Abos & Updates** | Meldungen bei automatischer Aktualisierung | Legt fest, ob Fortschritt und Zusammenfassung eingeblendet werden. |
| **Abos & Updates** | Spiegel-Modus Sicherung (%) | Maximaler Anteil an Dateien, der bei einem Sync auf einmal gelöscht werden darf. |
| **Abos & Updates** | Videobibliothek bereinigen | Entfernt verwaiste Einträge aus der Kodi-Datenbank, nachdem `.strm`-Dateien gelöscht wurden. |

### Hinweise & Lizenz

Inoffizielles Community-Add-on ohne Verbindung zu The Walt Disney Company. Es werden keine Videodateien heruntergeladen oder gehostet, sondern ausschließlich `.strm`-Verknüpfungen für `slyguy.disney.plus` erstellt. Veröffentlicht unter der [MIT-Lizenz](LICENSE).