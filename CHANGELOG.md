# Changelog

All notable changes to BakkyTrack are documented in this file.

## Unreleased

- Added immediate English, German and French language switching and system-language detection.
- Localized desktop and browser overlays, and added Qt catalog tooling and multilingual installation.

## [2.5.8] — 2026-10-13

- When leaving a match without a game-confirmed winner, the score at departure decides the result. Leading counts as a win, trailing counts as a loss, and ties are ignored.
- A game-confirmed winner from a match-end event or final state takes priority over the score.
- The log identifies departures that produced no result.

## [2.5.7] — 2026-10-06

- The StatsAPI-confirmed winner takes priority over the score, including forfeits. Leaving or destroying a match no longer creates a win or loss based on the score alone.
- Recover the result from the final game state, preserve match information before departure, and deduplicate match-end events.
- Save results and encounters in an off-thread SQLite transaction before MMR is available. Per-match deltas use a fresh lookup of the account’s own MMR.
- Write logs off the UI thread with a bounded queue. Load history and player encounters in the background. Rebuild the player overlay only when it is visible.
- Skip match endings with no confirmed winner.

## [2.5.6] — 2026-09-25

- Three session overlays: Harmony (light card), Focus (compact strip), and Orbit (circular dial).
- Statistics refresh immediately when changing the style or MMR display mode. The style list reads metadata without creating additional widgets.
- The main window has 16 px rounded corners, square corners in full-screen mode, and automatically restores rounded corners at normal size.

## [2.5.5] — 2026-09-25

- Simplified the interface with rounded cards, blue navigation, clearer hierarchy, and coordinated light and dark themes. The light theme is the default for new installations.
- Display the five latest matches on the dashboard and export the complete history to CSV.
- Route overlay shortcuts and StatsAPI notifications through the Qt thread for reliable display.
- Configure StatsAPI with the port selected in BakkyTrack, including custom ports.
- Index and batch history and encounter queries to reduce SQLite work.
- Explicitly close SQLite when the application exits.
- Restart reliably after changing the theme or language, and display the ampersand in navigation labels.

## [2.5.4] — 2026-09-24

- Fixed Epic ID parsing for the TAB overlay’s server fallback (`Epic|ID|0`).
- Prefer the BakkyTrack server for the local player’s statistics in the overlay.

## [2.5.3] — 2026-09-24

- The server also queries GetPlayerSkill through PsyNet to fill missing Casual and Extra Mode playlists.
- Removed the automatic Tracker.gg fallback for a single missing playlist.

## [2.5.2] — 2026-09-24

- Added a supplemental Tracker.gg lookup when RLAPI omits Casual or Extra Modes.
- Use the remembered player name so the fallback works after restarting.
- Display an MMR of zero correctly on the dashboard and overlay.

## [2.5.1] — 2026-09-24

- Initial fix for the Casual and Extra Mode fallback.

## [2.5.0] — 2026-09-24

- Added MMR for Casual, Extra Modes (Hoops, Rumble, Dropshot, Snow Day), and ranked 4v4 to the dashboard and TAB overlay.
- Fetch and cache these playlists through the MMR server and tracker.gg.
- Select playlists using menus in Statistics and overlay settings.

## [2.4.9] — 2026-09-24

- Rebuilt the application and Windows installer from the current code.

## [2.4.8] — 2026-09-10

### ⚡ Freeze prevention during Rocket League

- Consolidated XInput, DualSense HID, and SDL reads into one controller thread with a shared snapshot.
- Check XInput first and throttle HID/SDL scans when no controller is connected.
- Stop overlay timers when hidden, including animations, controller polling, scoreboard refreshes, and foreground checks.
- Fixed Windows click-through styles and foreground calls so overlays do not interfere with the active Rocket League window.
- The controller binding dialog now stops its worker cooperatively.
- Stop the controller reader when BakkyTrack exits.

### Verification

- Verified Python imports and compilation.
- Tested the controller reader with no controller attached.
- Checked the polling count and confirmed device enumeration was throttled.

## [2.4.7] — 2026-08-03

### 🎨 Redesigned interface

The app moves from a row of tabs to a proper dashboard layout.

- **new sidebar**: logo, navigation with an accent bar on the active entry, version at
  the bottom
- **new top bar**: current page title, StatsAPI status and detected player — visible
  from every page, including Settings, instead of only on the Stats tab
- **new stat tiles**: wins, win rate, losses, total, streak and session time now use
  solid colour tiles with an icon
- the window is no longer locked to 580 px wide and can be resized freely
- flat dark theme: pure-black background, dark grey cards, square corners, no gradients
- new palette — orange `#F5A623`, blue `#29ABE2`, green `#6DBE45`, red `#E8544F`
- the window background theme still used the old orange and blue, and clashed with the rest
- fix: hover colours were built by appending an alpha to a hex value, which Qt reads as
  `#AARRGGBB` — the shades were essentially random
- fix: white text on orange buttons was barely readable, now black

## [2.4.6] — 2026-08-03

### 🚀 Chromium is gone

The controller overlay was the only thing still needing a web engine: it rendered
`gamepad/overlay.html` inside a `QWebEngineView`. It is now drawn directly by Qt
(`QPainter` + `QSvgRenderer`) from the exact same SVG files.

- **Installer: 137.8 MB → 46.4 MB. Installed size: 417 MB → 125 MB.**
- no more `QtWebEngineProcess` when the controller overlay is on — **17 fewer threads
  and ~78 MB less RAM**
- the overlay now draws in-process instead of going through asynchronous JavaScript
- fix: the Xbox `Y` button and D-pad `up` arrow never lit up when pressed — the old
  stylesheet pointed them outside the sprite sheet. Same for the PS4 D-pad and `△`

Everything else is unchanged: same artwork, same layouts, same body colouring, and the
"minimalist" mode still uses its own canvas.

## [2.4.5] — 2026-08-03

### 🎯 Quieter StatsAPI handling

Rocket League streams a lot of events BakkyTrack has no use for. Measured over ~12
minutes of real play: **397 ball touches** and **512 clock ticks**, all fully decoded
and printed to the log panel before being dropped. Each log line costs ~0.4 ms on the
UI thread.

- added: unhandled events are now skipped straight from the raw bytes, before decoding
  and before logging — **2× fewer log lines during play**
- added: repeated events are logged once per second, with a `(+N ignored)` counter so
  nothing is hidden
- fix: the log file is flushed periodically instead of on every single line
- fix: a log line containing an arrow or an accent could raise on a non-UTF-8 console

## [2.4.4] — 2026-08-03

### ⚡ Lighter startup

- fix: the controller overlay started a Chromium process at launch even when it was
  turned off — **300 MB → 160 MB of RAM, 74 → 24 threads**

### 🔁 Server fallback extended

- added: `403` (Cloudflare) and `429` (rate limit) now fall back to the BakkyTrack
  server too, not just `404`
- note: still no peak MMR and no smurf detection for those players — Epic accounts only

### 🧭 New: tutorial page, title bar and account memory

- **new Tutorial page**: getting started, feature tour and FAQ
- **new title bar**: version badge, handle, theme toggle, language, settings and window
  buttons
- **remembered account**: the account detected in-game is saved, so your MMR shows up on
  the next launch without waiting for a match — with a "Change account" button to clear it
- **light theme** and a **launch-at-startup** option
- **Rocket League folder**: browse to it manually, or let BakkyTrack find it
- fix: scrolling a page over a slider or dropdown changed its value instead of scrolling
- fix: the tutorial and status messages mentioned an "SOS plugin" that does not exist —
  Rocket League exports these stats natively and BakkyTrack configures it for you

### 🔧 Fixes

- fix: Rocket League's folder is now auto-detected — Steam libraries on any drive, Epic
  manifests, the running game, then a drive scan — instead of only two hardcoded paths
- fix: a `config.json` re-saved by Notepad or PowerShell silently reset every setting
- fix: an unexpected error during a player lookup left that player without MMR for the
  rest of the session

## [2.4.3] — 2026-07-23

### 🧊 Fixes

- fix: the app progressively froze after 3–4 games — in-game MMR lookups piled up and
  flooded the UI thread
- fix: failed player lookups now back off instead of retrying in a loop
- fix: overlays refreshed far more often than needed
- fix: the in-app log panel grew endlessly during a session

### 📦 Smaller download

- Installer: **178.5 MB → 137.8 MB** — dropped unused OpenCV, QtWebEngine debug files
  and 51 unused languages

### 🔁 New: server fallback

- added: players tracker.gg doesn't know (`404`) now get their MMR from the BakkyTrack
  server instead of showing `[?]`

### 📋 New: logs

- added: app events are now saved to `%LOCALAPPDATA%\BakkyTrack\logs\` with timestamps —
  the `.exe` had no usable log before
