"""ui/main_window.py — MainApp (QMainWindow)."""
import os, sys, time, json, threading, base64, uuid
from copy import deepcopy
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from concurrent.futures import ThreadPoolExecutor

try: import pyautogui; PYAUTOGUI_AVAILABLE = True
except ImportError: PYAUTOGUI_AVAILABLE = False

from PyQt6.QtCore    import Qt, QTimer, QUrl, QEvent, QRectF
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QScrollArea, QFrame, QMessageBox, QProgressDialog,
    QSizeGrip
)
from PyQt6.QtGui import QPixmap, QIcon, QColor, QFont, QPainterPath, QRegion

from config import Config, BASE_DIR, OVERLAY_PORT, REFRESH_MS, DEFAULT_ICON_B64, PLAYLIST_NAMES, PLAYLIST_KEY_TO_ID, PLAYLIST_ID_TO_KEY, platform_from_id
from style import APP_STYLE, C_BG, C_TEXT, C_MUTE
from signals import AppSignals
from services.match import MatchService
from services.mmr import MMRService
from services.sound import SoundService
from services.developer_watch import developers_in_match
from services.updater import UpdaterService
from utils import (
    _key_display, _key_to_vk, SvgBackground, ResultOverlay,
    enforce_topmost, apply_obs_capture_flags,
)
from ui.tabs import StatsTab, OverlayAutoTab, SettingsTab
from services.db import DatabaseService
from services.obs_ws import OBSWebSocketService
from services.webhook import DiscordWebhookService
from ui.ingame_overlay import InGameMMROverlay
from ui.players_overlay import PlayersOverlayWindow
from ui.controller_overlay import ControllerOverlay
from ui.streamer_bar import StreamerModeBar
from ui.shell import Sidebar, TopBar, SIDEBAR_WIDTH
from ui.titlebar import TitleBar, WheelGuard
from ui.tutorial import TutorialTab
from version import __version__

from overlay_widgets import OverlayWindow, _CompactCard
from gamepad_state import get_gamepad_state, shutdown as shutdown_gamepad


class MainApp(QMainWindow):
    CORNER_RADIUS = 16

    def __init__(self):
        super().__init__()
        self.setWindowTitle("BakkyTrack")
        # La barre latérale occupe SIDEBAR_WIDTH : la fenêtre n'est plus figée
        # en largeur, mais garde de quoi afficher le contenu à côté.
        self.setMinimumSize(SIDEBAR_WIDTH + 650, 700)
        self.resize(SIDEBAR_WIDTH + 840, 820)
        self.config  = Config()
        self.signals = AppSignals()
        self.match   = MatchService(self.config, self.signals)
        self.mmr     = MMRService(self.config, self.signals)
        self.sound   = SoundService(self.config, self.signals)
        self.db      = DatabaseService()
        self.obs     = OBSWebSocketService(self.config, self.signals)
        self.webhook = DiscordWebhookService(self.config, self.signals)
        self.updater = UpdaterService(self.config, self.signals)
        # Thread pool centralisé pour toutes les tâches réseau/IO
        self._thread_pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="bakkytrack")
        # Un seul worker conserve l'ordre résultat -> enrichissement MMR -> fermeture.
        self._history_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="bakkytrack-history")
        self._pending_match_reports = []
        self._running = True
        self.overlay_win         = OverlayWindow()
        pos_main = self.config.get("pos_main_overlay")
        if pos_main and len(pos_main) == 2:
            screen = QApplication.primaryScreen().geometry()
            sw, sh = screen.width(), screen.height()
            x = int(pos_main[0]) if float(pos_main[0]) > 1.0 else int(pos_main[0] * sw)
            y = int(pos_main[1]) if float(pos_main[1]) > 1.0 else int(pos_main[1] * sh)
            self.overlay_win.move(int(x), int(y))
            
        self.players_overlay_win = PlayersOverlayWindow(self.sound, self.db, self.signals, self.config)
        self._developer_matches = {}
        self.result_overlay      = ResultOverlay()
        self.ingame_mmr_overlay  = InGameMMROverlay()
        self.ingame_mmr_overlay.set_show_peak(self.config.get("tab_show_peak", True))
        
        self.controller_overlay  = ControllerOverlay(
            self.config.get("controller_overlay_mode", "with_bg"),
            config=self.config)
        pos_ctrl = self.config.get("pos_ctrl_overlay")
        if pos_ctrl and len(pos_ctrl) == 2:
            screen = QApplication.primaryScreen().geometry()
            sw, sh = screen.width(), screen.height()
            x = int(pos_ctrl[0]) if float(pos_ctrl[0]) > 1.0 else int(pos_ctrl[0] * sw)
            y = int(pos_ctrl[1]) if float(pos_ctrl[1]) > 1.0 else int(pos_ctrl[1] * sh)
            self.controller_overlay.move(int(x), int(y))
            
        if self.config.get("controller_overlay_enabled", False):
            self.controller_overlay.show()
            
        self.streamer_bar        = StreamerModeBar()
        self._overlay_hold_active = False
        bg_theme = self.config.get("main_bg_theme", "modern")
        self._bg_widget = SvgBackground(bg_theme)
        self.stats_tab  = StatsTab(self)
        self.overlay_auto_tab  = OverlayAutoTab(self)
        self.settings_tab = SettingsTab(self)

        # Chaque onglet dans un QScrollArea pour permettre le scroll
        stats_scroll = QScrollArea()
        stats_scroll.setWidget(self.stats_tab)
        stats_scroll.setWidgetResizable(True)
        stats_scroll.setFrameShape(QFrame.Shape.NoFrame)
        stats_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        stats_scroll.setStyleSheet("background:transparent;border:none;")
        
        overlay_scroll = QScrollArea()
        overlay_scroll.setWidget(self.overlay_auto_tab)
        overlay_scroll.setWidgetResizable(True)
        overlay_scroll.setFrameShape(QFrame.Shape.NoFrame)
        overlay_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        overlay_scroll.setStyleSheet("background:transparent;border:none;")
        
        settings_scroll = QScrollArea()
        settings_scroll.setWidget(self.settings_tab)
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setFrameShape(QFrame.Shape.NoFrame)
        settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        settings_scroll.setStyleSheet("background:transparent;border:none;")
        
        # ── Coquille : barre latérale + bandeau + pile de pages ──────────
        self.tutorial_tab = TutorialTab(self)
        tutorial_scroll = QScrollArea()
        tutorial_scroll.setWidget(self.tutorial_tab)
        tutorial_scroll.setWidgetResizable(True)
        tutorial_scroll.setFrameShape(QFrame.Shape.NoFrame)
        tutorial_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        tutorial_scroll.setStyleSheet("background:transparent;border:none;")

        self._pages = QStackedWidget()
        self._pages.setStyleSheet("background:transparent;")
        for w in (stats_scroll, overlay_scroll, settings_scroll, tutorial_scroll):
            self._pages.addWidget(w)

        self._page_titles = ["Statistiques", "Overlay & Automatisation",
                             "Paramètres", "Tutoriel"]
        self.sidebar = Sidebar(
            [("◫", "Tableau de bord"), ("◉", "Overlay & Auto"),
             ("⚙", "Paramètres"), ("?", "Guide")],
            version=__version__)
        self.topbar = TopBar()

        right = QWidget()
        right.setStyleSheet("background:transparent;")
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)
        rv.addWidget(self.topbar)
        rv.addWidget(self._pages, 1)

        shell = QWidget()
        shell.setStyleSheet("background:transparent;")
        sh = QHBoxLayout(shell)
        sh.setContentsMargins(0, 0, 0, 0)
        sh.setSpacing(0)
        sh.addWidget(self.sidebar)
        sh.addWidget(right, 1)

        self.sidebar.navigated.connect(self._go_to_page)
        self._go_to_page(0)

        # Le bandeau reflète les mêmes signaux que la carte de connexion de
        # l'onglet Stats, mais reste visible sur toutes les pages.
        self.signals.status_changed.connect(self.topbar.set_status)
        self.signals.player_detected.connect(
            lambda name, _=None: self.topbar.set_player(name))

        self._bg_widget.add_widget(shell)

        # ── Fenêtre sans cadre + barre de titre maison ───────────────────
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.titlebar = TitleBar(
            self, app_name="BakkyTrack", version=__version__,
            handle=self.config.get("titlebar_handle", "@Dataky_"),
            theme=self.config.get("ui_theme", "dark"),
            lang=self.config.get("ui_language", "fr"))
        self.titlebar.theme_toggled.connect(self._on_theme_toggled)
        self.titlebar.language_changed.connect(self._on_language_changed)
        self.titlebar.settings_clicked.connect(lambda: self._go_to_page(2))

        root_w = QWidget()
        root_w.setObjectName("MainSurface")
        root_w.setStyleSheet(
            f"#MainSurface {{ background:{C_BG}; border-radius:{self.CORNER_RADIUS}px; }}")
        self._main_surface = root_w
        self._surface_radius = self.CORNER_RADIUS
        rl = QVBoxLayout(root_w)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        rl.addWidget(self.titlebar)
        rl.addWidget(self._bg_widget, 1)

        # Poignée de redimensionnement : une fenêtre sans cadre perd les bords
        grip_row = QHBoxLayout()
        grip_row.setContentsMargins(0, 0, 2, 2)
        grip_row.addStretch()
        grip_row.addWidget(QSizeGrip(root_w), 0,
                           Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)
        rl.addLayout(grip_row)

        self.setCentralWidget(root_w)
        self._update_corner_mask()

        # La molette ne doit plus modifier les curseurs/listes survolés
        self._wheel_guard = WheelGuard(self)
        QApplication.instance().installEventFilter(self._wheel_guard)
        self.signals.player_detected.connect(
            lambda name, _: setattr(self.match, "detected_player_name", name))
        self.signals.match_result.connect(self._handle_auto_match)
        self.signals.match_completed.connect(self._handle_completed_match)
        self.signals.own_mmr_fetched.connect(self._on_own_mmr_fetched)
        self.signals.players_updated.connect(self.players_overlay_win.update_players)
        self.signals.players_updated.connect(self._on_players_for_ingame)
        self.signals.players_updated.connect(self._on_developer_players)
        self.signals.trigger_sound.connect(self._trigger_sound)
        self.signals.press_key_sig.connect(self._handle_press_key)
        # Les boucles de raccourcis tournent hors du thread Qt. Un signal
        # remet l'affichage des fenêtres sur le thread de l'interface.
        self.signals.toggle_players_overlay.connect(self._toggle_players_overlay)
        self.signals.overlay_hold_changed.connect(self._on_overlay_hold_changed)
        self.signals.api_restart_required.connect(self._schedule_rl_restart_notice)
        self.signals.game_phase_changed.connect(self._on_game_phase_changed)
        self.signals.mmr_updated.connect(self._refresh_own_ingame_cache)
        self.signals.mmr_updated.connect(self._on_mmr_updated)
        # En .exe il n'y a pas de console : sans ce relais, le fichier de log ne
        # contient que les print() (config) et aucun événement applicatif.
        self.signals.log_event.connect(self._log_event_to_file)
        
        self.signals.update_available.connect(self._on_update_available)
        self.signals.update_download_progress.connect(self._on_update_progress)
        self.signals.update_downloaded.connect(self._on_update_downloaded)
        self.signals.update_error.connect(self._on_update_error)

        self._overlay_timer = QTimer(self)
        self._overlay_timer.timeout.connect(self._push_overlay)
        self._overlay_timer.start(REFRESH_MS)
        self._ingame_timer = QTimer(self)
        self._ingame_timer.timeout.connect(self._push_ingame_overlay)
        self._ingame_timer.start(700)
        self._running = True
        self._last_sse_stats: dict = {}
        self._last_overlay_stats: dict = {}
        self._start_http_server()
        self.match.start()
        
        # Lancement de la vérification des mises à jour
        self.updater.check_for_updates()
        
        self._start_hotkey_listener()
        self.fetch_mmr_async(force=True)
        # Restaurer le mode streamer depuis la config sauvegardée (NE PAS forcer à False)
        streamer_state = self.config.get("streamer_mode", False)
        if streamer_state:
            self._apply_streamer_mode(True)
            self._streamer_active = True
        else:
            self._streamer_active = False

        self._check_and_configure_rl_api()

        # Flags overlays : appliqués au démarrage si un réglage n'est pas
        # à sa valeur par défaut (mode capture OBS activé et/ou pin désactivé)
        if (self.config.get("obs_capture_mode", False)
                or not self.config.get("overlay_always_on_top", True)):
            self._reapply_overlay_flags()

    def _update_corner_mask(self):
        """Clippe aussi les enfants aux coins, y compris la barre latérale."""
        expanded = self.isMaximized() or self.isFullScreen()
        radius = 0 if expanded else self.CORNER_RADIUS
        if hasattr(self, "_main_surface") and self._surface_radius != radius:
            self._main_surface.setStyleSheet(
                f"#MainSurface {{ background:{C_BG}; border-radius:{radius}px; }}")
            self._surface_radius = radius
        if expanded:
            self.clearMask()
            return
        rect = self.rect()
        if rect.isEmpty():
            return
        path = QPainterPath()
        path.addRoundedRect(QRectF(rect), self.CORNER_RADIUS, self.CORNER_RADIUS)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_main_surface"):
            self._update_corner_mask()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and hasattr(self, "_main_surface"):
            self._update_corner_mask()

    @property
    def wins(self):               return self.match.wins
    @property
    def losses(self):             return self.match.losses
    @property
    def streak(self):             return self.match.streak
    @property
    def streak_type(self):        return self.match.streak_type
    @property
    def history(self):            return self.match.history
    @property
    def session_start(self):      return self.match.session_start
    @property
    def detected_player_name(self): return self.match.detected_player_name
    @property
    def all_mmr(self):            return self.mmr.all_mmr
    @property
    def selected_playlist(self):  return self.mmr.selected_playlist

    def add(self, t, auto=False, report=None):
        if t not in ("win", "loss"):
            return
        self.match.add(t, auto)
        if report is None:
            my_team = self.match.my_team
            report = {
                "my_team": my_team,
                "my_score": self.match.team_scores.get(my_team, 0),
                "opp_score": self.match.team_scores.get(1 - my_team, 0) if my_team in (0, 1) else 0,
                "players": deepcopy(self.match.current_players),
                "my_name": self.match.detected_player_name,
                "my_primary_id": self.match.detected_player_primary_id,
                "ended_at": time.time(),
            }
        rep = deepcopy(report)
        pl_key = PLAYLIST_ID_TO_KEY.get(rep.get("playlist_id"), self.selected_playlist)
        rep.update({"result": t, "playlist_key": pl_key,
                    "playlist": PLAYLIST_NAMES.get(pl_key, pl_key),
                    "report_id": rep.get("match_guid") or str(uuid.uuid4()),
                    "mmr_start": self.all_mmr.get(pl_key, {}).get("mmr")})
        rep.setdefault("ended_at", time.time())
        rep["encounters"] = []
        my_team = rep.get("my_team")
        for player in rep.get("players", []):
            name, pid = player.get("Name"), player.get("PrimaryId", "")
            if not name or player.get("TeamNum") not in (0, 1) or my_team not in (0, 1):
                continue
            if (pid and pid == rep.get("my_primary_id")) or name == rep.get("my_name"):
                continue
            role = "teammate" if player.get("TeamNum") == my_team else "opponent"
            rep["encounters"].append((name, platform_from_id(pid), role))
        self._pending_match_reports.append(rep)
        self._history_pool.submit(self._save_match_report, rep)
        # N'attend pas le MMR pour sauver le résultat; seuls les vrais fetchs
        # du compte enrichissent ensuite cette ligne.
        QTimer.singleShot(1000, lambda: self.fetch_mmr_async(force=True) if self._running else None)
        QTimer.singleShot(15000, lambda: self._expire_match_report(rep))
        active_guid = getattr(getattr(self.match, "_result_tracker", None), "active_guid", "")
        if auto and active_guid and rep.get("match_guid") and rep["match_guid"] != active_guid:
            # Un résultat ancien peut arriver après l'entrée dans un autre match.
            return
        # We schedule Auto-GG first, then ensure other automation macros run after it's done to prevent keyboard clashes!
        if self.config.get("auto_gg"):
            delay_g = int(float(self.config.get("auto_gg_delay", 4.0)) * 1000)
            QTimer.singleShot(delay_g, self._do_auto_gg)
        else:
            delay_g = -80

        if self.config.get("auto_queue"):
            delay_q = int(float(self.config.get("queue_delay", 2.0)) * 1000)
            if self.config.get("auto_gg"):
                delay_q = max(delay_q, delay_g + 80)
            QTimer.singleShot(delay_q, self._do_queue_action)

        if self.config.get("auto_freeplay"):
            delay_f = int(float(self.config.get("freeplay_delay", 3.0)) * 1000)
            if self.config.get("auto_gg"):
                delay_f = max(delay_f, delay_g + 80)
            QTimer.singleShot(delay_f, self._do_freeplay_action)

    def remove(self, t):      self.match.remove(t)
    def reset_session(self):  self.match.reset_session(self.mmr)

    def select_playlist(self, key):
        self.mmr.selected_playlist = key; self.signals.mmr_updated.emit()

    def highlight_playlist_btns(self, btns):
        from style import C_BLUE, C_BG3, C_TEXT, C_MUTE
        for k, b in btns.items():
            active = k == self.mmr.selected_playlist
            b.setStyleSheet(
                f"QPushButton{{background:{C_BLUE if active else C_BG3};"
                f"color:{C_TEXT if active else C_MUTE};border:none;border-radius:4px;"
                f"padding:5px 12px;font-size:9px;font-weight:700;}}"
                + ("" if active else f"QPushButton:hover{{color:{C_TEXT};}}"))

    _OBS_OVERLAY_TITLES = {
        "overlay_win":        "BakkyTrack Overlay - Stats MMR",
        "ingame_mmr_overlay": "BakkyTrack Overlay - MMR in-game (TAB)",
        "controller_overlay": "BakkyTrack Overlay - Manette",
        "ball_overlay":       "BakkyTrack Overlay - Vitesse balle",
    }

    def _overlay_flag_targets(self):
        targets = [
            (self.overlay_win,        self._OBS_OVERLAY_TITLES["overlay_win"]),
            (self.ingame_mmr_overlay, self._OBS_OVERLAY_TITLES["ingame_mmr_overlay"]),
            (self.controller_overlay, self._OBS_OVERLAY_TITLES["controller_overlay"]),
        ]
        ball = getattr(self.overlay_auto_tab, "_ball_overlay_win", None)
        if ball is not None:
            targets.append((ball, self._OBS_OVERLAY_TITLES["ball_overlay"]))
        return targets

    def _reapply_overlay_flags(self):
        """Réapplique les flags fenêtre des overlays selon la config
        (mode capture OBS + épinglage premier plan)."""
        obs_mode = self.config.get("obs_capture_mode", False)
        on_top   = self.config.get("overlay_always_on_top", True)
        for w, title in self._overlay_flag_targets():
            try:
                apply_obs_capture_flags(w, title, obs_mode, on_top=on_top)
            except Exception as e:
                self.signals.log_event.emit(f"[Overlay] Erreur flags: {e}")

    def apply_obs_capture_mode(self, enabled: bool):
        """Active/désactive le mode capture OBS sur tous les overlays.

        En mode OBS, les fenêtres d'overlay perdent le flag Qt.Tool et
        reçoivent un titre : elles apparaissent alors dans la liste
        « Capture de fenêtre » d'OBS.
        """
        self.config["obs_capture_mode"] = enabled
        self._reapply_overlay_flags()
        self.signals.log_event.emit(
            "[OBS] Mode capture activé — overlays visibles dans « Capture de fenêtre »"
            if enabled else "[OBS] Mode capture désactivé")

    def apply_overlay_pin(self, enabled: bool):
        """Épingle (défaut) ou dé-épingle les overlays.

        Dé-épinglé : les overlays peuvent passer derrière les autres
        fenêtres. Ré-épinglé : ils reviennent toujours au premier plan.
        """
        self.config["overlay_always_on_top"] = enabled
        self._reapply_overlay_flags()
        self.signals.log_event.emit(
            "[Overlay] Épinglage activé — overlays toujours au premier plan"
            if enabled else "[Overlay] Épinglage désactivé — les overlays peuvent passer derrière")

    def fetch_mmr_async(self, force=False):
        self.mmr.fetch_async(
            self.match.detected_player_name,
            self.match.detected_player_primary_id, force=force)

    def reconnect_statsapi(self):
        port_str = self.stats_tab.get_port()
        try: port = int(port_str)
        except ValueError: port = self.config["statsapi_port"]
        self.match.restart(port)

    def _handle_auto_match(self, val):
        if val.startswith("__auto__"):
            self._handle_completed_match({"result": val[8:]})

    def _handle_completed_match(self, report):
        if not self._running:
            return
        result = report.get("result")
        if result not in ("win", "loss"):
            return
        self.add(result, auto=True, report=report if "my_score" in report else None)
        if self.config.get("result_overlay_enabled", True):
            self.result_overlay.show_result(result, self.config.get("result_overlay_theme", "auto"))
        stats = self._build_stats_dict(); stats["result"] = result
        self._push_sse("result", stats)

    def _trigger_sound(self, event_key: str):
        self.sound.trigger_sound(event_key)

    def _handle_press_key(self, key_str: str, delay: float):
        def _do():
            if delay > 0: time.sleep(delay)
            self._press_key(key_str)
        self._thread_pool.submit(_do)

    def _play_sound(self, file_str):
        self.sound.play_sound(file_str)

    def _press_key(self, key_str):
        if not key_str: return
        try:
            if key_str.startswith("key:"):
                if PYAUTOGUI_AVAILABLE: pyautogui.press(key_str[4:])
            elif key_str.startswith("mouse:"):
                btn_name = key_str[6:]
                if PYAUTOGUI_AVAILABLE:
                    btn_map = {"left": "left", "right": "right", "middle": "middle", "x1": "left", "x2": "right"}
                    pyautogui.click(button=btn_map.get(btn_name, "left"))
                    self.signals.log_event.emit(f"[Auto] Souris {btn_name}")
            else:
                if PYAUTOGUI_AVAILABLE: pyautogui.press(key_str)
        except Exception as e:
            self.signals.log_event.emit(f"[Auto] Erreur touche: {e}")

    def _do_queue_action(self):
        key = self.config.get("queue_key", "key:return")
        self.signals.log_event.emit(f"[Auto] Rejouer → {_key_display(key)}")
        self._thread_pool.submit(self._press_key, key)

    def _do_freeplay_action(self):
        key = self.config.get("freeplay_key", "key:f")
        self.signals.log_event.emit(f"[Auto] Freeplay → {_key_display(key)}")
        self._thread_pool.submit(self._press_key, key)

    def _do_auto_gg(self):
        key = self.config.get("auto_gg_key", "key:t")
        text = self.config.get("auto_gg_text", "gg")
        self.signals.log_event.emit(f"[Auto] Auto-GG → '{text}'")
        
        def _macro():
            self._press_key(key)
            time.sleep(0.04)  # Minimum delay to allow Rocket League chat box to focus (40ms)
            try:
                import pyautogui
                # Instantaneous pyautogui text writing
                pyautogui.write(text)
                time.sleep(0.01)  # Minimal buffer before pressing Enter
                pyautogui.press("enter")
            except Exception as e:
                self.signals.log_event.emit(f"[Auto] Erreur macro: {e}")
        self._thread_pool.submit(_macro)

    def _on_theme_toggled(self, theme: str):
        """Enregistre le thème choisi et propose de relancer.

        Beaucoup de widgets portent une feuille de style posée à la
        construction : seul un redémarrage garantit un rendu homogène."""
        if self.config.get("ui_theme", "dark") == theme:
            return
        self.config["ui_theme"] = theme
        self.config.save()
        self._prompt_restart("Thème", "clair" if theme == "light" else "sombre")

    def _on_language_changed(self, lang: str):
        if self.config.get("ui_language", "fr") == lang:
            return
        self.config["ui_language"] = lang
        self.config.save()
        self._prompt_restart("Langue", "Français" if lang == "fr" else "English")

    def _prompt_restart(self, what: str, value: str):
        box = QMessageBox(self)
        box.setWindowTitle(what)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"{what} : {value}")
        box.setInformativeText(
            "Le changement sera appliqué au prochain démarrage.\n"
            "Redémarrer BakkyTrack maintenant ?")
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec() == QMessageBox.StandardButton.Yes:
            self._restart_app()

    def _restart_app(self):
        """Relance l'exécutable puis ferme l'instance courante."""
        try:
            import subprocess
            if getattr(sys, "frozen", False):
                args = [sys.executable]
            else:
                args = [sys.executable, os.path.abspath(sys.argv[0])]
            env = dict(os.environ)
            for k in ("_MEIPASS", "_MEIPASS2"):
                env.pop(k, None)
            # La nouvelle instance attend la fin de celle-ci avant de prendre
            # le mutex et le port HTTP local.
            env["BAKKYTRACK_RESTART_PARENT"] = str(os.getpid())
            subprocess.Popen(args, env=env, close_fds=True)
        except Exception as e:
            self.signals.log_event.emit(f"[UI] Redémarrage impossible : {str(e)[:60]}")
            return
        QTimer.singleShot(0, self.close)

    def _go_to_page(self, index: int):
        """Affiche une page et synchronise barre latérale et titre."""
        self._pages.setCurrentIndex(index)
        self.sidebar.select(index)
        if 0 <= index < len(self._page_titles):
            self.topbar.set_title(self._page_titles[index])

    def _log_event_to_file(self, msg: str):
        """Recopie les événements applicatifs dans le fichier de log."""
        try:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}")
        except Exception:
            pass

    def _on_game_phase_changed(self, phase: str):
        if phase == "lobby":
            self.sound.clear_opponents_cache(self.match.detected_player_primary_id)
            self.signals.log_event.emit("[MMR] Cache in-game réinitialisé pour le nouveau match.")

        if not self.config.get("streamer_mode", False): return
        if phase == "lobby": self._apply_streamer_bar(True)
        elif phase == "ingame": self._apply_streamer_bar(False)

    def _apply_streamer_bar(self, show: bool):
        if show:
            self.streamer_bar.show(); self.sound.mute_system_audio()
        else:
            self.streamer_bar.hide(); self.sound.restore_system_audio()

    def _apply_streamer_mode(self, enabled: bool):
        if enabled:
            self._apply_streamer_bar(True)
            self.signals.log_event.emit("[Streamer] Mode activé — barre noire + mute son")
        else:
            self._apply_streamer_bar(False)
            self.signals.log_event.emit("[Streamer] Mode désactivé — son restauré")

    def _build_stats_dict(self):
        total = self.wins + self.losses
        wr    = round(self.wins / total * 100) if total > 0 else 0
        d     = self.mmr.all_mmr.get(self.mmr.selected_playlist, {})
        tier_id = d.get("tier_id", 0)
        div_id = d.get("div_id", 0)
        mmr = d.get("mmr", 0)
        from utils import estimate_division_progress
        prog = estimate_division_progress(tier_id, div_id, mmr)
        return {
            "wins": self.wins, "losses": self.losses, "total": total, "winrate": wr,
            "streak_val": self.streak, "streak_type": self.streak_type or "",
            "mmr": mmr, "mmr_change": d.get("mmr_change", 0),
            "rank": d.get("rank", ""), "tier_id": tier_id,
            "div_id": div_id,
            "div_prog": prog
        }

    def _push_overlay(self):
        stats = self._build_stats_dict()
        if stats != self._last_overlay_stats:
            self._last_overlay_stats = stats
            self.overlay_win.update_stats(stats)
            if stats != self._last_sse_stats:
                self._last_sse_stats = stats
                self._push_sse("stats", stats)  # _push_sse est déjà asynchrone
            self.overlay_auto_tab.refresh_preview(stats)

    def _start_hotkey_listener(self):
        threading.Thread(target=self._hotkey_loop, daemon=True).start()
        threading.Thread(target=self._overlay_hold_loop, daemon=True).start()

    def _hotkey_loop(self):
        if sys.platform != "win32": return
        try: import ctypes
        except ImportError: return
        # _cfg_refresh à 20 pour lire la touche configurée dès la 1re itération
        prev_pressed  = False; cached_key = None; cached_vk = None; _cfg_refresh = 20
        # self._running (et non self.match._running) : un restart() du MatchService
        # mettait _running à False 250ms et tuait définitivement cette boucle.
        while self._running:
            time.sleep(0.1); _cfg_refresh += 1
            if _cfg_refresh >= 20:
                _cfg_refresh = 0
                new_key = self.config.get("players_overlay_key", "key:f7")
                if new_key != cached_key: cached_key = new_key; cached_vk = _key_to_vk(new_key)
            if cached_vk is None: continue
            state = ctypes.windll.user32.GetAsyncKeyState(cached_vk)
            pressed = bool(state & 0x8000)
            if pressed and not prev_pressed:
                self.signals.toggle_players_overlay.emit()
            prev_pressed = pressed

    def _toggle_players_overlay(self):
        if self.players_overlay_win.isVisible(): self.players_overlay_win.hide()
        else: self.players_overlay_win.show()

    _MMRSVC_TO_PL_ID = PLAYLIST_KEY_TO_ID

    def _mmrsvc_to_ingame_entry(self) -> dict:
        playlists = {}
        for key, pl_id in self._MMRSVC_TO_PL_ID.items():
            d = self.mmr.all_mmr.get(key, {})
            mmr_val = d.get("mmr")
            if mmr_val is not None:
                entry = {"mmr": mmr_val, "tier_name": d.get("rank", "Unranked"), "tier_id": d.get("tier_id", 0)}
                peak = d.get("peak_mmr")
                if peak: entry["peak_mmr"] = peak
                playlists[pl_id] = entry
        return {"status": "ok", "playlists": playlists, "timestamp": time.time()}

    def _on_mmr_updated(self, mmr_data=None):
        self._refresh_own_ingame_cache()

    def _emit_recent_history(self):
        try:
            self.signals.history_updated.emit(self.db.get_history(limit=5), "")
        except Exception as exc:
            self.signals.history_updated.emit([], str(exc))

    def request_history_refresh(self):
        if self._running:
            self._history_pool.submit(self._emit_recent_history)

    def _save_match_report(self, report):
        try:
            self.db.add_match_report(report)
            self.db.prefetch_encounters([name for name, _, _ in report.get("encounters", [])])
            self.signals.encounters_updated.emit()
            self._emit_recent_history()
        except Exception as exc:
            self.signals.log_event.emit(f"[Historique] Sauvegarde impossible : {exc}")

    def _update_report_mmr(self, report, mmr_end, change):
        try:
            self.db.update_match_mmr(report["report_id"], mmr_end, change)
            self._emit_recent_history()
        except Exception as exc:
            self.signals.log_event.emit(f"[Historique] MMR indisponible : {exc}")

    def _on_own_mmr_fetched(self, snapshot):
        if not self._running:
            return
        started = snapshot.get("fetch_started_at", 0)
        for pl_key, values in snapshot.get("playlists", {}).items():
            candidates = [rep for rep in self._pending_match_reports
                          if rep["playlist_key"] == pl_key
                          and started >= rep["ended_at"]
                          and (not rep.get("my_primary_id")
                               or snapshot.get("primary_id") == rep["my_primary_id"])]
            mmr_end = values.get("mmr")
            if not candidates or mmr_end is None:
                continue
            # Si plusieurs matchs attendent une réponse, leur delta individuel
            # n'est pas connu. Ne pas attribuer le delta de session à chacun.
            latest = candidates[-1]
            change = None
            baseline = latest.get("mmr_start")
            if len(candidates) == 1 and baseline is not None:
                change = mmr_end - baseline
            self._history_pool.submit(self._update_report_mmr, latest, mmr_end, change)
            for rep in candidates:
                self._pending_match_reports.remove(rep)
                delta = change if rep is latest else None
                self.webhook.send_match_result(rep["result"], rep["my_score"], rep["opp_score"], delta)

    def _expire_match_report(self, report):
        if not self._running or report not in self._pending_match_reports:
            return
        self._pending_match_reports.remove(report)
        self.webhook.send_match_result(report["result"], report["my_score"], report["opp_score"], None)

    def _prefetch_encounters(self, names):
        try:
            self.db.prefetch_encounters(names)
            self.signals.encounters_updated.emit()
        except Exception as exc:
            self.signals.log_event.emit(f"[Historique joueurs] {exc}")

    def _refresh_own_ingame_cache(self):
        my_pid = self.match.detected_player_primary_id
        if my_pid:
            self.sound.refresh_own_ingame_cache(my_pid, self._mmrsvc_to_ingame_entry())

    def _on_players_for_ingame(self, players: list):
        my_pid = self.match.detected_player_primary_id
        self.sound.fetch_players_for_ingame(players, my_pid, self._mmrsvc_to_ingame_entry)
        if self._running:
            self._history_pool.submit(self._prefetch_encounters, [p.get("Name") for p in players])

    def _on_developer_players(self, players: list):
        found = developers_in_match(players, self.config.get("developer_accounts", ""))
        for key, name in found.items():
            if key not in self._developer_matches:
                self.signals.log_event.emit(f"[Développeur détecté dans le match] {name}")
                self.signals.trigger_sound.emit("developer_detected")
        self._developer_matches = found
        if hasattr(self, "settings_tab"):
            self.settings_tab.update_developer_status(found)

    @property
    def _ingame_stats_cache(self):
        return self.sound.ingame_stats_cache

    def _push_ingame_overlay(self):
        if not self.ingame_mmr_overlay.isVisible(): return
        self._do_overlay_refresh()

    def _is_overlay_hotkey_pressed(self) -> bool:
        if sys.platform != "win32": return False
        import ctypes
        htype = self.config.get("overlay_hotkey_type", "key")
        if htype == "controller":
            btn = self.config.get("overlay_hotkey_controller_btn", 0)
            if btn == 0: return False
            # Pas de pump() ici : on est sur un thread secondaire et
            # get_gamepad_state() pompe déjà SDL lui-même (thread-safe).
            xi = get_gamepad_state()
            return bool(xi and (xi.Gamepad.wButtons & btn) == btn)
        else:
            key = self.config.get("overlay_hotkey_key", "key:tab")
            if not key: return False
            vk = _key_to_vk(key)
            if vk is None: return False
            return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)

    def _overlay_hold_loop(self):
        if sys.platform != "win32": return
        was_pressed = False; cfg_refresh = 0
        while self._running:
            time.sleep(0.1); cfg_refresh += 1
            if cfg_refresh >= 20: cfg_refresh = 0
            pressed = self._is_overlay_hotkey_pressed()
            if pressed and not was_pressed:
                self.signals.overlay_hold_changed.emit(True)
            elif not pressed and was_pressed:
                self.signals.overlay_hold_changed.emit(False)
            was_pressed = pressed

    def _on_overlay_hold_changed(self, pressed: bool):
        if pressed:
            self._on_overlay_hold_start()
        else:
            self._on_overlay_hold_end()

    def _on_overlay_hold_start(self):
        if not self.ingame_mmr_overlay.isVisible():
            self._overlay_hold_active = True
            self._do_overlay_refresh(); self.ingame_mmr_overlay.show()
            if not hasattr(self, "_overlay_hold_refresh_timer"):
                self._overlay_hold_refresh_timer = QTimer(self)
                self._overlay_hold_refresh_timer.timeout.connect(self._do_overlay_refresh)
            self._overlay_hold_refresh_timer.start(1000)

    def _do_overlay_refresh(self):
        # Un seul snapshot du cache (copie thread-safe) pour la comparaison ET l'affichage
        stats_cache = self.sound.ingame_stats_cache
        new_data = (
            self.match.current_players, str(stats_cache),
            self.mmr.selected_playlist,
            self.config.get("tab_rank_mode", "2v2"),
            self.match.current_game_state,
            self.config.get("smurf_detection_enabled", True))
        if getattr(self, "_last_ingame_data", None) == new_data:
            return
        self._last_ingame_data = new_data
        self.ingame_mmr_overlay.set_data(
            self.match.current_players, stats_cache,
            self.mmr.selected_playlist,
            rank_mode=self.config.get("tab_rank_mode", "2v2"),
            game_state=self.match.current_game_state,
            smurf_enabled=self.config.get("smurf_detection_enabled", True))
        self.ingame_mmr_overlay._rebuild()

    def _on_overlay_hold_end(self):
        if getattr(self, "_overlay_hold_active", False):
            self._overlay_hold_active = False
            if hasattr(self, "_overlay_hold_refresh_timer"):
                self._overlay_hold_refresh_timer.stop()
            self.ingame_mmr_overlay.hide()

    def closeEvent(self, event):
        try:
            screen = QApplication.primaryScreen().geometry()
            sw, sh = screen.width(), screen.height()
            self.config["pos_main_overlay"] = (self.overlay_win.x() / sw, self.overlay_win.y() / sh)
            self.config["pos_ctrl_overlay"] = (self.controller_overlay.x() / sw, self.controller_overlay.y() / sh)
            if getattr(self.overlay_auto_tab, "_ball_overlay_win", None):
                self.config["pos_ball_overlay"] = (self.overlay_auto_tab._ball_overlay_win.x() / sw, self.overlay_auto_tab._ball_overlay_win.y() / sh)
            self.config.save()
        except Exception: pass
        self._running = False
        try: self._overlay_timer.stop()
        except Exception: pass
        try: self._ingame_timer.stop()
        except Exception: pass
        self.match.stop()
        # Ne pas laisser le pool d'IO garder le processus vivant après la
        # fermeture (les workers de ThreadPoolExecutor ne sont pas daemon).
        try:
            self._thread_pool.shutdown(wait=False, cancel_futures=True)
        except TypeError:  # Python < 3.9, pour les installations portables
            try: self._thread_pool.shutdown(wait=False)
            except Exception: pass
        except Exception: pass
        self.obs.disconnect()
        for w in (self.overlay_win, self.players_overlay_win, self.result_overlay,
                  self.ingame_mmr_overlay, self.controller_overlay, self.streamer_bar):
            try: w.close()
            except Exception: pass
        try: self.sound.restore_system_audio()
        except Exception: pass
        try:
            import pygame as _pg
            if _pg.mixer.get_init(): _pg.mixer.quit(); _pg.quit()
        except Exception: pass
        try: shutdown_gamepad()
        except Exception: pass
        # Les résultats déjà reçus doivent être commit même si l'utilisateur
        # ferme aussitôt l'application. Fermer SQLite après les travaux en file.
        self._history_pool.submit(self.db.close)
        self._history_pool.shutdown(wait=False)
        super().closeEvent(event)
        # Certaines fenêtres d'overlay peuvent être masquées mais encore
        # enregistrées comme top-level Qt ; demander explicitement la sortie
        # évite que l'event loop reste en arrière-plan après la fermeture.
        app = QApplication.instance()
        if app is not None:
            app.quit()

    OVERLAYS_DIR = os.path.join(BASE_DIR, "overlays")

    @staticmethod
    def _load_overlay(name: str) -> bytes:
        base = MainApp.OVERLAYS_DIR
        for candidate in [os.path.join(base, name), os.path.join(base, name + ".html")]:
            try:
                with open(candidate, "rb") as f: return f.read()
            except FileNotFoundError: pass
        return b""

    def _start_http_server(self):
        app = self
        app._sse_clients = []
        # Sérialise les écritures SSE : le keepalive (thread du handler) et les
        # pushs de stats (threads _push_sse) écrivent sur les mêmes sockets —
        # sans verrou les trames s'entremêlent et corrompent le flux (OBS fige).
        app._sse_lock = threading.Lock()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.lstrip("/")
                if path.endswith(".html") and "/" not in path:
                    data = app._load_overlay(path)
                    if data:
                        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
                        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(data)
                    else:
                        msg = f"Overlay '{path}' introuvable dans overlays/".encode()
                        self.send_response(404); self.send_header("Content-Type", "text/plain")
                        self.end_headers(); self.wfile.write(msg)
                elif self.path == "/stats":
                    payload = json.dumps(app._build_stats_dict()).encode()
                    self.send_response(200); self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(payload)
                elif self.path == "/events":
                    self.send_response(200); self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.send_header("Connection", "keep-alive"); self.end_headers()
                    try:
                        data = json.dumps(app._build_stats_dict())
                        with app._sse_lock:
                            self.wfile.write(f"event: stats\ndata: {data}\n\n".encode()); self.wfile.flush()
                    except Exception: return
                    app._sse_clients.append(self.wfile)
                    try:
                        while True:
                            time.sleep(15)
                            with app._sse_lock:
                                self.wfile.write(b": keepalive\n\n"); self.wfile.flush()
                    except Exception: pass
                    finally:
                        try: app._sse_clients.remove(self.wfile)
                        except ValueError: pass
                else:
                    self.send_response(404); self.end_headers()

            def log_message(self, *a): pass

        def run():
            try: ThreadingHTTPServer(("127.0.0.1", OVERLAY_PORT), Handler).serve_forever()
            except Exception as e: print(f"[HTTP] {e}")
        threading.Thread(target=run, daemon=True).start()

    def _push_sse(self, event_type: str, data: dict):
        """Push SSE asynchrone — jamais d'écriture socket sur le thread GUI
        (un client OBS lent/déconnecté bloquerait l'application)."""
        if not hasattr(self, "_sse_clients") or not self._sse_clients: return
        threading.Thread(target=self._push_sse_impl,
                         args=(event_type, data), daemon=True).start()

    def _push_sse_impl(self, event_type: str, data: dict):
        msg = f"event: {event_type}\ndata: {json.dumps(data)}\n\n".encode()
        dead = []
        with self._sse_lock:
            for wfile in list(self._sse_clients):
                try: wfile.write(msg); wfile.flush()
                except Exception: dead.append(wfile)
        for w in dead:
            try: self._sse_clients.remove(w)
            except ValueError: pass

    # ── Auto-Updater ──────────────────────────────────────────────────────────
    def _on_update_available(self, version, notes, download_url):
        msg = QMessageBox(self)
        msg.setWindowTitle("Mise à jour disponible")
        msg.setText(f"La version v{version} de BakkyTrack est disponible !\n\n{notes}")
        msg.setInformativeText("Voulez-vous la télécharger et l'installer maintenant ?")
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg.setDefaultButton(QMessageBox.StandardButton.Yes)
        
        if msg.exec() == QMessageBox.StandardButton.Yes:
            self._progress_dialog = QProgressDialog("Téléchargement de la mise à jour...", "Annuler", 0, 100, self)
            self._progress_dialog.setWindowTitle("Mise à jour")
            self._progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
            self._progress_dialog.setAutoClose(True)
            self._progress_dialog.show()
            self.updater.download_update(download_url)

    def _on_update_progress(self, percent):
        if hasattr(self, '_progress_dialog') and not self._progress_dialog.wasCanceled():
            self._progress_dialog.setValue(percent)

    def _on_update_downloaded(self, dest_path):
        if hasattr(self, '_progress_dialog'):
            self._progress_dialog.setValue(100)
        self.updater.apply_update_and_restart(dest_path)

    def _on_update_error(self, err_msg):
        if hasattr(self, '_progress_dialog'):
            self._progress_dialog.cancel()
        QMessageBox.warning(self, "Erreur de mise à jour", f"Le téléchargement a échoué :\n{err_msg}")

    def _check_and_configure_rl_api(self):
        """Lance la vérification de l'API RL dans un thread pour ne pas bloquer le GUI."""
        import threading
        threading.Thread(target=self._check_and_configure_rl_api_impl, daemon=True).start()

    _RL_VARIANTS = ["rocketleague", "Rocket League", "RocketLeague"]

    def _rl_config_dirs_default(self):
        """Emplacements d'installation classiques (Epic / Steam sur C:)."""
        import os
        base_paths = [
            r"C:\Program Files\Epic Games", r"C:\Program Files (x86)\Epic Games",
            r"C:\Program Files (x86)\Steam\steamapps\common", r"C:\Program Files\Steam\steamapps\common",
        ]
        found = []
        for base in base_paths:
            if not os.path.exists(base):
                continue
            for variant in self._RL_VARIANTS:
                cfg_dir = os.path.join(base, variant, "TAGame", "Config")
                if os.path.exists(cfg_dir):
                    found.append(cfg_dir)
        return found

    def _rl_config_dirs_from_steam_libraries(self):
        """Lit les bibliothèques Steam déclarées (libraryfolders.vdf).

        Couvre les installations sur un second disque, cas le plus fréquent."""
        import os, re
        found = []
        vdf_candidates = [
            r"C:\Program Files (x86)\Steam\steamapps\libraryfolders.vdf",
            r"C:\Program Files\Steam\steamapps\libraryfolders.vdf",
        ]
        for vdf in vdf_candidates:
            if not os.path.exists(vdf):
                continue
            try:
                with open(vdf, encoding="utf-8", errors="replace") as f:
                    content = f.read()
            except Exception:
                continue
            # Les entrées "path" du VDF pointent la racine de chaque bibliothèque.
            for lib in re.findall(r'"path"\s+"([^"]+)"', content):
                lib = lib.replace("\\\\", "\\")
                for variant in self._RL_VARIANTS:
                    cfg_dir = os.path.join(lib, "steamapps", "common", variant,
                                           "TAGame", "Config")
                    if os.path.exists(cfg_dir):
                        found.append(cfg_dir)
        return found

    def _rl_config_dirs_from_epic_manifests(self):
        """Lit les manifestes Epic (%PROGRAMDATA%) pour trouver le dossier réel."""
        import os, json as _json
        found = []
        man_dir = os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"),
                               "Epic", "EpicGamesLauncher", "Data", "Manifests")
        if not os.path.isdir(man_dir):
            return found
        try:
            entries = os.listdir(man_dir)
        except Exception:
            return found
        for name in entries:
            if not name.lower().endswith(".item"):
                continue
            try:
                with open(os.path.join(man_dir, name), encoding="utf-8", errors="replace") as f:
                    data = _json.load(f)
            except Exception:
                continue
            loc = data.get("InstallLocation") or ""
            disp = (data.get("DisplayName") or "").lower()
            if not loc or "rocket league" not in disp.replace("-", " "):
                continue
            cfg_dir = os.path.join(loc, "TAGame", "Config")
            if os.path.exists(cfg_dir):
                found.append(cfg_dir)
        return found

    def _rl_config_dirs_from_running_process(self):
        """Déduit le dossier depuis RocketLeague.exe s'il tourne déjà.

        Fonctionne quelle que soit l'installation (disque, launcher, portable)."""
        import os
        found = []
        try:
            import psutil
        except Exception:
            return found
        try:
            for proc in psutil.process_iter(["name", "exe"]):
                try:
                    pname = (proc.info.get("name") or "").lower()
                    if pname not in ("rocketleague.exe", "rocket league.exe"):
                        continue
                    exe = proc.info.get("exe")
                    if not exe:
                        continue
                    # ...\<RL>\Binaries\Win64\RocketLeague.exe → remonter de 3 crans
                    root = os.path.dirname(os.path.dirname(os.path.dirname(exe)))
                    cfg_dir = os.path.join(root, "TAGame", "Config")
                    if os.path.exists(cfg_dir):
                        found.append(cfg_dir)
                except Exception:
                    continue
        except Exception:
            pass
        return found

    def _rl_config_dirs_scan_drives(self):
        """Dernier recours : balaye les disques locaux à profondeur limitée.

        Ne descend que dans les racines de jeux courantes pour éviter de parcourir
        tout le disque (coûteux et inutile)."""
        import os, string
        found = []
        roots = []
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if not os.path.exists(drive):
                continue
            for sub in ("SteamLibrary/steamapps/common", "Steam/steamapps/common",
                        "Games", "Epic Games", "Program Files/Epic Games",
                        "Program Files (x86)/Steam/steamapps/common"):
                roots.append(os.path.join(drive, sub.replace("/", os.sep)))
        for root in roots:
            if not os.path.isdir(root):
                continue
            for variant in self._RL_VARIANTS:
                cfg_dir = os.path.join(root, variant, "TAGame", "Config")
                if os.path.exists(cfg_dir):
                    found.append(cfg_dir)
        return found

    def _rl_config_dirs_from_setting(self):
        """Dossier choisi à la main dans les Paramètres (prioritaire).

        On accepte aussi bien la racine du jeu que le dossier TAGame/Config."""
        import os
        raw = (self.config.get("rl_install_path", "") or "").strip()
        if not raw:
            return []
        candidates = [
            os.path.join(raw, "TAGame", "Config"),
            raw,
        ]
        for c in candidates:
            if os.path.isdir(c) and os.path.basename(c).lower() == "config":
                return [c]
            if os.path.isdir(c):
                return [c] if os.path.isdir(os.path.join(c)) and "config" in c.lower() else []
        return []

    def _find_rl_config_dirs(self):
        """Cherche les dossiers de config RL, du moins coûteux au plus coûteux.

        On ne s'arrête pas au premier trouvé : une même machine peut avoir la
        version Epic ET la version Steam, et les deux doivent être configurées."""
        manual = self._rl_config_dirs_from_setting()
        if manual:
            self.signals.log_event.emit(f"[API] Dossier Rocket League défini manuellement.")
            return manual
        found = list(self._rl_config_dirs_default())
        strategies = [
            ("bibliothèques Steam", self._rl_config_dirs_from_steam_libraries),
            ("manifestes Epic",     self._rl_config_dirs_from_epic_manifests),
            ("processus RL",        self._rl_config_dirs_from_running_process),
            ("scan des disques",    self._rl_config_dirs_scan_drives),
        ]
        for label, strategy in strategies:
            if found:
                break  # les emplacements standards ont suffi
            try:
                extra = strategy()
            except Exception as e:
                self.signals.log_event.emit(f"[API] Détection ({label}) échouée : {str(e)[:60]}")
                continue
            if extra:
                self.signals.log_event.emit(f"[API] Rocket League trouvé via {label}.")
                found.extend(extra)
        # Dédoublonnage en conservant l'ordre
        seen, uniq = set(), []
        for d in found:
            key = os.path.normcase(os.path.abspath(d))
            if key not in seen:
                seen.add(key)
                uniq.append(d)
        return uniq

    def _check_and_configure_rl_api_impl(self):
        import os, re, subprocess
        found = self._find_rl_config_dirs()
        if not found:
            self.signals.log_event.emit(
                "[API] Dossier de config Rocket League introuvable — "
                "configure le port manuellement dans l'onglet Stats.")

        needs_modification = False
        try:
            port = int(self.config.get("statsapi_port", 49123))
            if not 1 <= port <= 65535:
                raise ValueError("port hors plage")
        except (TypeError, ValueError):
            port = 49123
        ini_content = f"[TAGame.MatchStatsExporter_TA]\nPacketSendRate=15\nPort={port}\n"
        
        for cfg_dir in found:
            ini_path = os.path.join(cfg_dir, "DefaultStatsAPI.ini")
            if os.path.exists(ini_path):
                try:
                    with open(ini_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    if (not re.search(r"(?m)^[ \t]*PacketSendRate[ \t]*=[ \t]*15[ \t]*$", content)
                            or not re.search(rf"(?m)^[ \t]*Port[ \t]*=[ \t]*{port}[ \t]*$", content)):
                        needs_modification = True
                except Exception:
                    needs_modification = True
            else:
                needs_modification = True
        
        if needs_modification and found:
            for cfg_dir in found:
                ini_path = os.path.join(cfg_dir, "DefaultStatsAPI.ini")
                try:
                    with open(ini_path, "w", encoding="utf-8") as f:
                        f.write(ini_content)
                except Exception:
                    pass
            
            try:
                # hide console window
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                out = subprocess.run(["tasklist"], capture_output=True, text=True, startupinfo=si)
                if "rocketleague.exe" in out.stdout.lower() or "rocket league.exe" in out.stdout.lower():
                    self.signals.log_event.emit("[API] API reconfigurée - Jeu en cours, notification affichée.")
                    self.signals.api_restart_required.emit()
            except Exception as e:
                self.signals.log_event.emit(f"[API] Erreur verification tasklist : {e}")

    def _schedule_rl_restart_notice(self):
        QTimer.singleShot(2000, self._show_rl_restart_notice)

    def _show_rl_restart_notice(self):
        QMessageBox.information(
            self, "API configurée automatiquement",
            "La StatsAPI de Rocket League a été configurée.\n\n"
            "Redémarre Rocket League pour appliquer les changements.")
