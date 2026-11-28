# YouTube für Kodi, deutsche Fassung (Branch `kodi-de`)

Dieser Branch ist ein Fork von **[anxdpanic/plugin.video.youtube](https://github.com/anxdpanic/plugin.video.youtube)**.
Er enthält den jeweils aktuellen Stand des Originals (`master`) und zusätzlich die unten aufgeführten
Änderungen. Was das Add-on allgemein kann, beschreibt die README des Originals weiter unten.

Der Branch `master` dieses Forks ist eine unveränderte Kopie des Originals.

## Änderungen gegenüber dem Original

Neue Funktionen sind Einstellungen und so voreingestellt, dass sich das Add-on ohne Zutun wie das
Original verhält (Ausnahme: die Mediathek, siehe unten).

| Änderung | Einstellung (Vorgabe) |
|---|---|
| Deutsche Übersetzung aller Texte (`resource.language.de_de`) und deutsche Beschreibung in `addon.xml` | – |
| „Zu ‚Später ansehen‘ hinzufügen“ im Kontextmenü von Videos, in der Ordneransicht und in der TV-Oberfläche (nicht bei Livestreams) | – |
| Automatisches „Mag ich“: Ein Video bekommt ein „Mag ich“, sobald der eingestellte Anteil gelaufen ist oder es bis zum Ende läuft. Nur bei Anmeldung, nur für noch nicht bewertete Videos, nie bei Livestreams. Danach fragt „Video nach dem Ansehen bewerten“ des Originals nicht mehr nach | Allgemein → Konten: „Videos automatisch mit ‚Mag ich‘ bewerten“ (aus), „‚Mag ich‘ ab (% gesehen)“ (90 %) |
| Eintrag „TV-Oberfläche“ im Hauptmenü ausblendbar | Menü: „TV-Oberfläche im Hauptmenü anzeigen“ (an) |
| Add-on-Logo als Poster für alle Hauptmenüpunkte, für Skins wie Aeon Tajo, die neben der Liste das Poster des Ordners zeigen | Menü: „Add-on-Logo als Poster im Hauptmenü verwenden“ (aus) |
| Mediathek: YouTubes erste Zeile ohne Titel erscheint nicht mehr als Ordner „Empfohlen“, ihre Einträge stehen direkt in der Liste (ohne die, die es dort schon gibt). Musik, Filme & Serien, Podcasts und Meine Videos lassen sich ausblenden | Menü: „YouTube-Bereiche in der Mediathek anzeigen“ (an) |

Die eigenen Texte haben die IDs ab 30900, damit neue Texte des Originals (fortlaufend ab 30001) nicht mit
ihnen zusammenstoßen.

## Installieren

Es gibt keine fertigen Zips. Ein installierbares Zip entsteht aus dem Branch mit

```bash
git archive --format=zip -o plugin.video.youtube.zip kodi-de plugin.video.youtube
```

In Kodi dann über Add-ons → „Aus ZIP-Datei installieren“. Die Add-on-ID ist dieselbe wie beim Original,
das Zip ersetzt also eine vorhandene Installation von plugin.video.youtube.

## Abgleich mit dem Original

Die Action [Abgleich mit dem Original](.github/workflows/upstream-sync.yml) läuft jeden Montag früh und
lässt sich unter „Actions“ auch von Hand starten. Sie

1. holt `master` des Originals und hört auf, wenn es nichts Neues gibt,
2. mergt es in `kodi-de` und lässt `ruff` und `pytest` laufen,
3. schiebt bei Erfolg `kodi-de` und die Kopie des Originals in `master` nach GitHub,
4. prüft, ob die deutsche Übersetzung zu jedem englischen Text einen Eintrag hat,
5. eröffnet ein Issue mit dem Label `upstream-abgleich`, wenn der Merge Konflikte hat, Tests fehlschlagen,
   der Push abgelehnt wird oder neue Texte übersetzt werden müssen. Bei einem Konflikt oder roten Tests
   bleibt `kodi-de` unverändert.

Ein Konflikt wird von Hand gelöst: Original mergen, die eigenen Änderungen wieder einbauen, Tests grün,
fehlende deutsche Texte ergänzen, pushen, Issue schließen. Ändert das Original selbst Dateien unter
`.github/workflows/`, lehnt GitHub den Push der Action ab; dann den Merge ebenfalls von Hand pushen.

---

# YouTube (plugin.video.youtube)

A Kodi video add-on that browses YouTube with the TV layout: the TV sidebar, shelves,
subscriptions, library and search, full video information, and DASH/HLS playback through
InputStream Adaptive. It targets Kodi 21 (Omega) and later.

## Screenshots

| | |
|---|---|
| ![Main menu](plugin.video.youtube/resources/screenshots/screenshot-01.jpg) | ![Search results](plugin.video.youtube/resources/screenshots/screenshot-02.jpg) |
| The main menu in Kodi's video window | Search results |
| ![TV interface](plugin.video.youtube/resources/screenshots/screenshot-03.jpg) | ![TV interface sidebar](plugin.video.youtube/resources/screenshots/screenshot-04.jpg) |
| The TV interface: the focused video's details over its channel art, with shelves below | The TV interface with its sidebar open |
| ![Settings](plugin.video.youtube/resources/screenshots/screenshot-05.jpg) | |
| Playback settings | |

## Features

- **Two ways to browse:** the add-on's folders in Kodi's own video window, using the skin's views,
  or the TV interface, a full-screen window laid out like the YouTube TV app.
- **Menus:** the TV guide entries (Search, Home, Shorts, Subscriptions, Library and topics),
  channel pages, playlists, related videos and paging.
- **Sign-in:** TV device code, with multiple accounts and an optional "Who's watching?" prompt.
- **Playback:** a DASH manifest built from direct stream URLs, HLS for live streams, captions
  plus auto-translated tracks, and the Shorts feed as a playlist.
- **Customisation:** show, hide or reorder main-menu items, pin channels, hide Shorts or
  watched videos, and set preferred quality, codec, HDR and audio track.

## Paths from earlier versions

The add-on also accepts the plugin paths earlier versions of plugin.video.youtube used, so existing
`.strm` files, favourites and keymaps keep working:

| Path | Opens |
|---|---|
| `/play/?video_id=ID` (`&seek=` or `&start=` seconds) | the video |
| `/play/?playlist_id=ID` (`&order=default\|reverse\|shuffle`, `&video_id=` first video) | the playlist, playing |
| `/channel/UC…/` | the channel |
| `/playlist/ID/`, `/channel/…/playlist/ID/` | the playlist |
| `/channel/mine/playlists/`, `/special/saved_playlists/` | your playlists |
| `/special/related_videos/?video_id=ID` | related videos |
| `/special/recommendations/` | Home |
| `/special/my_subscriptions/` | the Subscriptions feed |
| `/subscriptions/list/` | subscribed channels |
| `/search/?q=…`, `/kodion/search/query/?q=…` | search results |
| `/kodion/search/input/`, `/kodion/search/list/`, `/kodion/search/remove/?q=…` | new search, search history, remove a search |
| `/kodion/playback_history/` | your YouTube history |
| `/kodion/watch_later/list/` | Watch later |
| `/uri2addon/?uri=LINK` (a YouTube link, as phone remotes like Yatse share it) | the video, playlist or channel it points at |

## Development

```sh
pip install -r requirements-dev.txt
ruff check .
pytest
```

To build an installable zip for Kodi's **Install from zip file**:

```sh
python scripts/package.py
```

## License

GPL-3.0-only. See [LICENSE](LICENSE).
