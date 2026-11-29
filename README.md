# 📊 BakkyTrack – Rocket League Companion Suite

**English** · [Deutsch](docs/README.de.md) · [Français](docs/README.fr.md) · [Translation guide](docs/TRANSLATIONS.md)

**BakkyTrack** is a Python and PyQt6 toolkit for Rocket League on Windows. It gives competitive players and streamers advanced statistics, overlays, and automation designed to minimize impact on game performance.

Choose the light or dark theme from the title bar. New installations use the light theme and follow the system language when it is supported. Use the language menu in the title bar to switch immediately between English, German, French, and the system default. English serves as the fallback.

## ✨ Main features

### Detect known developer accounts in a match

Under **Settings → Developer Detection**, add one verified developer account ID per line, for example `Epic|id|0 ; name`. In the player overlay (**F7**), right-click a player to copy their `PrimaryId`. Verify the account identity before adding it. A username alone is insufficient. When a listed account joins your match, BakkyTrack displays **KNOWN DEV** by its name and plays a one-time alert. Choose the sound under **Settings → Sounds**. If no file is selected, BakkyTrack uses the Windows alert sound.

The local StatsAPI exposes match participants. It provides neither the “Developer” title nor the account’s global presence. An unknown online status indicates the account is absent from your current match.

### 🎮 1. In-game scoreboard overlay (TAB)

- **Live MMR.** Hold `TAB` to display each player’s current MMR next to their name on the native scoreboard.
- **Peak MMR.** Display the highest recorded MMR, such as `Peak [1520]`, to assess an opponent’s rank history at a glance.
- **Automatic positioning.** The overlay adjusts to the screen resolution and aspect ratio, including 1080p, 1440p, 4K, and 21:9, and aligns with the blue and orange team rows.
- **Rank and playlist icons.** Identify rank and playlist with badges on the scoreboard.

### 🕵️ 2. Smurf detection and player overlay

- **Smurf detection by rank.** BakkyTrack checks player profiles in real time. It displays **⚠️ Smurf?** beside a player when either threshold for their rank is met.
  - **Champion and above.** Fewer than **250 wins** or a TRN Score below **150,000**.
  - **Diamond and Platinum.** Fewer than **120 wins** or a TRN Score below **80,000**.
- **Player overlay (F7).** A floating frosted-glass overlay lists the players in your current match by team.
- **Quick profile link.** Click a player to open their stats on `tracker.network` in your default browser.

### 🖥️ 3. Customizable floating desktop overlays

Double-click the overlay to choose a style.

- **Scoreboard** uses the Rocket League blue-versus-orange layout with a center bar.
- **Glassmorphism** uses frosted glass, 3D highlights, and a dynamic win rate bar.
- **HUD** uses a tactical design with green CRT scanlines.
- **Vivid** uses bright color blocks.
- **Compact** uses a single streamlined row.
- **Harmony** is a light card with rank, MMR, wins, losses, and win rate.
- **Focus** is a compact dark strip for a corner of the display.
- **Orbit** is a circular dial with a win rate ring.

The **controller overlay** shows live Xbox or PlayStation inputs with a transparent or solid background. The **ball speed overlay** displays live ball speed in km/h during training or matches. BakkyTrack restores overlay positions on restart.

### 🔊 4. Event sounds and streamer mode

Assign custom `.wav` or `.mp3` sounds to goals scored and conceded, saves and epic saves, demolitions dealt and received, and shots off the crossbar. **Streamer mode** can mute Rocket League audio outside matches and cover sensitive on-screen information.

### ⚡ 5. Automation and macros

- **Auto-GG** types and sends a custom message such as `gg` at the end of a match.
- **Auto-Queue** starts searching for another match.
- **Auto-Skip Replays** presses the configured key when a goal replay begins.
- **Auto-Freeplay** opens Free Play after a match.

### 🌐 6. Local HTTP and SSE server for browser sources

The built-in server listens locally on port **49124**.

- **SSE (`/events`)** streams live statistics to web pages or OBS browser sources.
- **REST (`/stats`)** returns the current session statistics as JSON.

### 💾 7. Local SQLite history

BakkyTrack records matches in a local SQLite database. **Statistics → Recent Matches** shows the last five matches with the score and MMR change. **Export CSV** saves the full history for use in Excel or LibreOffice.

## 🚀 Installation and startup

Install Python **3.11+** and the dependencies.

```powershell
python -m pip install PyQt6 pygame pyautogui requests obsws-python pyyaml
python main.py
```

## ⚙️ Quick setup

1. Open **Settings** and enter your platform and exact username as a fallback for automatic detection. Steam uses the 64-bit Steam ID.
2. Launch Rocket League. BakkyTrack detects the game session and starts tracking.
3. To receive Discord summaries, enable **Send match results to Discord** and paste your webhook URL.
4. To switch scenes in OBS, configure the WebSocket host, port, and password, then set the in-game and lobby scenes.

## Translation note

The English translation was created with the assistance of ChatGPT based on the original French content. The German translation is an AI-assisted draft derived from the English version and is pending human review. Both translations may contain inaccuracies or unintended differences in meaning. Corrections from native speakers are welcome.
