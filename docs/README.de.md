# 📊 BakkyTrack – Werkzeuge für Rocket League

[English](../README.md) · **Deutsch** · [Français](README.fr.md) · [Übersetzungsleitfaden](TRANSLATIONS.md)

**BakkyTrack** ist eine in Python und PyQt6 entwickelte Werkzeugsammlung für Rocket League unter Windows. Sie bietet Spielern und Streamern erweiterte Statistiken, Overlays und Automatisierungen, die die Spielleistung möglichst wenig beeinträchtigen.

Über die Titelleiste kannst du zwischen einem hellen und einem dunklen Design wechseln. Bei einer Neuinstallation sind das helle Design und die Systemsprache voreingestellt. Im Sprachmenü kannst du sofort zwischen Englisch, Deutsch, Französisch und der Systemsprache wechseln. Wenn die Systemsprache nicht unterstützt wird, erscheint die Oberfläche auf Englisch.

## ✨ Hauptfunktionen

### Bekannte Entwicklerkonten in Matches erkennen

Trage unter **Einstellungen → Entwicklererkennung** pro Zeile eine verifizierte Entwicklerkonto-ID ein, zum Beispiel `Epic|id|0 ; Name`. Im Spieler-Overlay (**F7**) kopierst du per Rechtsklick die `PrimaryId` eines Spielers. Prüfe die Identität des Kontos vor dem Eintragen. Der Benutzername allein reicht nicht aus. Sobald ein gelistetes Konto deinem Match beitritt, erscheint **BEKANNTER ENTWICKLER** neben dessen Namen und ein einmaliger Hinweiston ertönt. Unter **Einstellungen → Töne** kannst du dafür eine Datei auswählen. Ohne Datei verwendet BakkyTrack den Windows-Hinweiston.

Die lokale StatsAPI liefert die Teilnehmer des aktuellen Matches. Sie stellt weder den Titel „Developer“ noch die plattformweite Online-Präsenz bereit. Ein unbekannter Onlinestatus bedeutet, dass das Konto im aktuellen Match fehlt.

### 🎮 1. Punktetafel-Overlay im Spiel (TAB)

- **Aktuelle MMR.** Halte `TAB` gedrückt, um die aktuelle MMR jedes Spielers neben seinem Namen auf der Punktetafel einzublenden.
- **MMR-Bestwert.** Der höchste erfasste Wert, etwa `Bestwert [1520]`, hilft dabei, die Ränge deiner Gegner einzuordnen.
- **Automatische Positionierung.** Das Overlay passt sich der Auflösung und dem Seitenverhältnis an, etwa 1080p, 1440p, 4K oder 21:9. Es richtet sich an den Zeilen der blauen und orangefarbenen Teams aus.
- **Rang- und Spiellistensymbole.** Symbole auf der Punktetafel zeigen Rang und Spielliste an.

### 🕵️ 2. Smurf-Erkennung und Spieler-Overlay

- **Smurf-Erkennung nach Rang.** BakkyTrack prüft Spielerprofile in Echtzeit. Erfüllt ein Profil mindestens eines der Kriterien seines Rangs, erscheint der Hinweis **⚠️ Smurf?** neben dem Namen.
  - **Champion und höher.** Weniger als **250 Siege** oder ein TRN Score unter **150.000**.
  - **Diamant und Platin.** Weniger als **120 Siege** oder ein TRN Score unter **80.000**.
- **Spieler-Overlay (F7).** Ein schwebendes Overlay in Milchglasoptik listet die Spieler des aktuellen Matches nach Team auf.
- **Profil im Browser.** Klicke auf einen Spieler, um seine Statistik auf `tracker.network` im Standardbrowser zu öffnen.

### 🖥️ 3. Anpassbare Desktop-Overlays

Wähle das Layout per Doppelklick auf das Overlay.

- **Scoreboard** zeigt die für Rocket League typischen blauen und orangefarbenen Seiten mit einer Leiste in der Mitte.
- **Glassmorphism** bietet Milchglasoptik, räumliche Lichtakzente und eine dynamische Siegquotenleiste.
- **HUD** verwendet ein taktisches Design mit grünen Röhrenmonitor-Zeilen.
- **Vivid** verwendet kräftige Farbflächen.
- **Compact** fasst die Statistik in einer Zeile zusammen.
- **Harmony** ist eine helle Karte mit Rang, MMR, Siegen, Niederlagen und Siegquote.
- **Focus** ist eine kompakte dunkle Leiste für eine Ecke des Bildschirms.
- **Orbit** zeigt die Siegquote als Ring auf einer runden Anzeige.

Das **Controller-Overlay** zeigt Eingaben eines Xbox- oder PlayStation-Controllers mit transparentem oder deckendem Hintergrund. Das **Balltempo-Overlay** zeigt im Training und im Match das aktuelle Balltempo in km/h an. BakkyTrack stellt die Overlay-Positionen beim Neustart wieder her.

### 🔊 4. Ereignistöne und Streamer-Modus

Weise Toren, Gegentoren, Paraden, epischen Paraden, eigenen und gegnerischen Zerstörungen sowie Lattentreffern eigene `.wav`- oder `.mp3`-Töne zu. Der **Streamer-Modus** kann den Ton von Rocket League außerhalb von Matches stummschalten und sensible Informationen auf dem Bildschirm verdecken.

### ⚡ 5. Automatisierungen und Makros

- **Auto-GG** tippt und sendet am Matchende eine eigene Nachricht wie `gg`.
- **Auto-Queue** sucht automatisch nach einem neuen Match.
- **Auto-Skip Replays** drückt die konfigurierte Taste, sobald eine Torwiederholung beginnt.
- **Auto-Freeplay** startet nach dem Match das freie Training.

### 🌐 6. Lokaler HTTP- und SSE-Server für Browserquellen

Der integrierte Server ist lokal über Port **49124** erreichbar.

- **SSE (`/events`)** überträgt die laufende Statistik an Webseiten und OBS-Browserquellen.
- **REST (`/stats`)** liefert die aktuelle Sitzungsstatistik als JSON.

### 💾 7. Lokaler SQLite-Verlauf

BakkyTrack speichert Matches lokal in einer SQLite-Datenbank. Unter **Statistik → Letzte Matches** findest du die letzten fünf Spiele mit Spielstand und MMR-Änderung. Über **CSV exportieren** lässt sich der vollständige Verlauf für Excel oder LibreOffice speichern.

## 🚀 Installation und Start

Installiere Python **3.11+** und die Abhängigkeiten.

```powershell
python -m pip install PyQt6 pygame pyautogui requests obsws-python pyyaml
python main.py
```

## ⚙️ Schnelle Einrichtung

1. Gib unter **Einstellungen** deine Plattform und deinen genauen Benutzernamen ein, falls die automatische Erkennung fehlschlägt. Verwende für Steam deine 64-Bit-Steam-ID.
2. Starte Rocket League. BakkyTrack erkennt die Spielsitzung und beginnt mit der Aufzeichnung.
3. Aktiviere für Discord-Zusammenfassungen **Matchergebnisse an Discord senden** und füge deine Webhook-URL ein.
4. Richte für automatische Szenenwechsel in OBS WebSocket-Host, Port und Passwort sowie die Lobby- und Spielszene ein.

## Hinweis zur Übersetzung

Die englische Übersetzung wurde mit Unterstützung von ChatGPT auf Grundlage des französischen Originals erstellt. Die deutsche Fassung ist ein KI-unterstützter Entwurf auf Basis der englischen Version und wartet auf eine menschliche Prüfung. Beide Übersetzungen können Ungenauigkeiten oder unbeabsichtigte Bedeutungsunterschiede enthalten. Korrekturen von Muttersprachlern sind willkommen.
