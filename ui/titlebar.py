"""ui/titlebar.py — Barre de titre personnalisée et garde-molette.

Deux éléments indépendants de la logique métier :
  * WheelGuard : empêche la molette de modifier un curseur ou une liste
    déroulante survolés ; le geste va au défilement de la page.
  * TitleBar : barre de titre maison (fenêtre sans cadre) avec identité,
    pseudo, bascule de thème, choix de langue, réglages et boutons système.
"""
from PyQt6.QtCore import Qt, QObject, QEvent, QPoint, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QPushButton, QApplication,
    QSlider, QComboBox, QAbstractSpinBox, QScrollArea,
)
from PyQt6.QtGui import QCursor

from style import C_BG, C_BG2, C_BG3, C_TEXT, C_MUTE, C_BLUE, C_RED

TITLEBAR_HEIGHT = 44


class WheelGuard(QObject):
    """Rend la molette inoffensive sur les contrôles à valeur.

    Sans ce filtre, faire défiler la page en passant au-dessus d'un curseur
    de volume changeait la valeur au lieu de faire défiler. Le geste est
    réacheminé vers la zone de défilement parente."""

    _TARGETS = (QSlider, QComboBox, QAbstractSpinBox)

    def eventFilter(self, obj, event):
        if event.type() != QEvent.Type.Wheel or not isinstance(obj, self._TARGETS):
            return False
        area = self._scroll_area(obj)
        if area is None:
            return False   # hors zone de défilement : comportement Qt normal
        # Dans une page qui défile, la molette fait toujours défiler — même si
        # le contrôle a le focus. Qt donne le focus au premier widget focusable,
        # si bien que se fier au focus laissait passer le tout premier curseur.
        # Le réglage à la souris reste possible par cliquer-glisser, et au
        # clavier avec les flèches.
        QApplication.sendEvent(area.viewport(), event)
        return True   # jamais transmis au contrôle lui-même

    @staticmethod
    def _scroll_area(widget):
        p = widget.parent()
        while p is not None:
            if isinstance(p, QScrollArea):
                return p
            p = p.parent()
        return None


class _SysButton(QPushButton):
    """Bouton système (réduire / agrandir / fermer)."""

    def __init__(self, glyph, danger=False, parent=None):
        super().__init__(glyph, parent)
        self.setFixedSize(44, TITLEBAR_HEIGHT)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        hover = C_RED if danger else C_BG3
        fg_hover = "#FFFFFF" if danger else C_TEXT
        self.setStyleSheet(f"""
            QPushButton {{ background:transparent; color:{C_MUTE};
                           border:none; font-size:13px; }}
            QPushButton:hover {{ background:{hover}; color:{fg_hover}; }}
        """)


class _IconButton(QPushButton):
    """Petit bouton d'action de la barre de titre."""

    def __init__(self, glyph, tooltip="", checkable=False, parent=None):
        super().__init__(glyph, parent)
        self.setFixedSize(30, 26)
        self.setCheckable(checkable)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        if tooltip:
            self.setToolTip(tooltip)
        self.setStyleSheet(f"""
            QPushButton {{ background:transparent; color:{C_MUTE};
                           border:none; border-radius:4px; font-size:13px; }}
            QPushButton:hover {{ background:{C_BG3}; color:{C_TEXT}; }}
            QPushButton:checked {{ background:{C_BG3}; color:{C_BLUE}; }}
        """)


class TitleBar(QWidget):
    """Barre de titre : identité à gauche, pseudo au centre, actions à droite."""

    theme_toggled = pyqtSignal(str)     # "dark" | "light"
    language_changed = pyqtSignal(str)  # "fr" | "en"
    settings_clicked = pyqtSignal()

    def __init__(self, window, app_name="BakkyTrack", version="",
                 handle="", theme="dark", lang="fr", parent=None):
        super().__init__(parent)
        self._win = window
        self._theme = theme
        self._lang = lang
        self.setFixedHeight(TITLEBAR_HEIGHT)
        self.setObjectName("TitleBar")
        self.setStyleSheet(f"#TitleBar {{ background:{C_BG2}; border-bottom:1px solid {C_BG3}; }}")
        self._drag_offset = None

        h = QHBoxLayout(self)
        h.setContentsMargins(10, 0, 0, 0)
        h.setSpacing(8)

        # ── Identité ─────────────────────────────────────────────────────
        mark = QLabel("B")
        mark.setFixedSize(25, 25)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setStyleSheet(f"background:{C_BLUE};color:#FFFFFF;font-size:12px;"
                           f"font-weight:900;border-radius:8px;")
        name = QLabel(app_name)
        name.setStyleSheet(f"color:{C_TEXT};font-size:12px;font-weight:800;"
                           f"background:transparent;")
        self._version = QLabel(f"v{version}" if version else "")
        self._version.setStyleSheet(
            f"background:{C_BG3};color:{C_MUTE};font-size:9px;font-weight:700;"
            f"padding:3px 8px;border-radius:8px;")
        h.addWidget(mark)
        h.addWidget(name)
        h.addWidget(self._version)
        h.addStretch()

        # ── Pseudo, centré ───────────────────────────────────────────────
        self._handle = QLabel(handle)
        self._handle.setStyleSheet(f"color:{C_MUTE};font-size:11px;font-weight:600;"
                                   f"background:transparent;")
        h.addWidget(self._handle)
        h.addStretch()

        # ── Thème ────────────────────────────────────────────────────────
        self._light_btn = _IconButton("☀", "Thème clair", checkable=True)
        self._dark_btn = _IconButton("☾", "Thème sombre", checkable=True)
        self._light_btn.clicked.connect(lambda: self._set_theme("light"))
        self._dark_btn.clicked.connect(lambda: self._set_theme("dark"))
        h.addWidget(self._light_btn)
        h.addWidget(self._dark_btn)
        h.addSpacing(4)

        # ── Langue ───────────────────────────────────────────────────────
        self._lang_btn = QPushButton()
        self._lang_btn.setFixedHeight(26)
        self._lang_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._lang_btn.setToolTip("Langue / Language")
        self._lang_btn.setStyleSheet(f"""
            QPushButton {{ background:transparent; color:{C_TEXT};
                           border:none; border-radius:8px;
                           padding:0 8px; font-size:11px; font-weight:700; }}
            QPushButton:hover {{ background:{C_BG3}; }}
        """)
        self._lang_btn.clicked.connect(self._toggle_language)
        h.addWidget(self._lang_btn)

        gear = _IconButton("⚙", "Paramètres")
        gear.clicked.connect(self.settings_clicked.emit)
        h.addWidget(gear)
        h.addSpacing(6)

        # ── Boutons système ──────────────────────────────────────────────
        mini = _SysButton("—")
        mini.clicked.connect(self._win.showMinimized)
        self._maxi = _SysButton("□")
        self._maxi.clicked.connect(self._toggle_max)
        close = _SysButton("✕", danger=True)
        close.clicked.connect(self._win.close)
        h.addWidget(mini)
        h.addWidget(self._maxi)
        h.addWidget(close)

        self._sync_theme_buttons()
        self._sync_language_button()

    # ── État ─────────────────────────────────────────────────────────────
    def set_handle(self, text: str):
        self._handle.setText(text or "")

    def _set_theme(self, theme: str):
        self._theme = theme
        self._sync_theme_buttons()
        self.theme_toggled.emit(theme)

    def _sync_theme_buttons(self):
        self._light_btn.setChecked(self._theme == "light")
        self._dark_btn.setChecked(self._theme == "dark")

    def _toggle_language(self):
        self._lang = "en" if self._lang == "fr" else "fr"
        self._sync_language_button()
        self.language_changed.emit(self._lang)

    def _sync_language_button(self):
        # Pas d'emoji drapeau : Windows ne les rend pas et affiche « FR »/« GB »
        # en lettres, ce qui doublait le libellé.
        self._lang_btn.setText(self._lang.upper())

    def _toggle_max(self):
        if self._win.isMaximized() or self._win.isFullScreen():
            self._win.showNormal()
            self._maxi.setText("□")
        else:
            self._win.showMaximized()
            self._maxi.setText("❐")

    # ── Déplacement de la fenêtre ────────────────────────────────────────
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = e.globalPosition().toPoint() - self._win.frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e):
        if self._drag_offset is not None and e.buttons() & Qt.MouseButton.LeftButton:
            if self._win.isMaximized() or self._win.isFullScreen():   # « décoller » une fenêtre agrandie
                self._win.showNormal()
                self._maxi.setText("□")
                self._drag_offset = QPoint(self._win.width() // 2, TITLEBAR_HEIGHT // 2)
            self._win.move(e.globalPosition().toPoint() - self._drag_offset)
            e.accept()

    def mouseReleaseEvent(self, e):
        self._drag_offset = None

    def mouseDoubleClickEvent(self, e):
        self._toggle_max()
