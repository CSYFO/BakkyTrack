"""Palette et composants de l'interface BakkyTrack.

Surfaces douces, cartes arrondies et accent bleu inspirés des principes de
lisibilité et de retenue des interfaces HarmonyOS. Les couleurs des équipes
Rocket League restent distinctes de l'accent de navigation.
"""
from PyQt6.QtCore    import Qt
from PyQt6.QtWidgets import QFrame, QLabel, QPushButton, QHBoxLayout, QVBoxLayout
from PyQt6.QtGui     import QCursor, QFont, QLinearGradient, QColor

# ── Palettes ─────────────────────────────────────────────────────────────
_ACCENTS = {
    "C_BLUE": "#438FF4", "C_BLUE2": "#2475DB",
    "C_ORG": "#F3A447",  "C_ORG2": "#D18B35",
    "C_GREEN": "#41BA8A", "C_GREEN2": "#299B70",
    "C_GOLD": "#E8BC54",
    "C_RED": "#E46D73",  "C_RED2": "#C9545B",
    "C_CYAN": "#56B9DB", "C_PURPLE": "#9675D9", "C_PINK": "#DA79A8",
    "C_ORG_HOVER": "#D08D1D",
}

THEMES = {
    "dark": dict(
        C_BG="#101827", C_BG2="#1B2638", C_BG3="#29374C",
        C_TEXT="#F5F8FF", C_MUTE="#A7B4C8",
        C_GLASS="rgba(218,231,249,0.10)", C_GLASS_HOVER="rgba(218,231,249,0.18)",
        C_BG3_HOVER="#35465F",
        **_ACCENTS),
    "light": dict(
        C_BG="#EDF3FA", C_BG2="#FFFFFF", C_BG3="#EAF1F9",
        C_TEXT="#17283F", C_MUTE="#64758D",
        C_GLASS="rgba(42,81,132,0.08)", C_GLASS_HOVER="rgba(42,81,132,0.16)",
        C_BG3_HOVER="#DAE8F7",
        **_ACCENTS),
}


def _read_theme_name() -> str:
    """Thème enregistré. Lu sans importer config (qui importe style)."""
    import os, json
    try:
        path = os.path.join(os.environ.get("LOCALAPPDATA", ""),
                            "BakkyTrack", "config.json")
        with open(path, encoding="utf-8-sig") as f:
            name = json.load(f).get("ui_theme", "light")
        return name if name in THEMES else "light"
    except Exception:
        return "light"


THEME_NAME = _read_theme_name()
globals().update(THEMES[THEME_NAME])

# Déclarations explicites : évitent les avertissements d'outils statiques et
# documentent ce que le thème fournit.
C_BG: str; C_BG2: str; C_BG3: str; C_TEXT: str; C_MUTE: str
C_BLUE: str; C_BLUE2: str; C_ORG: str; C_ORG2: str
C_GREEN: str; C_GREEN2: str; C_GOLD: str; C_RED: str; C_RED2: str
C_CYAN: str; C_PURPLE: str; C_PINK: str
C_GLASS: str; C_GLASS_HOVER: str; C_BG3_HOVER: str; C_ORG_HOVER: str

R_CARD = "16px"
R_CTRL = "9px"

# ── « Dégradés » — conservés pour compatibilité, désormais en aplat ───────
GRADIENT_BLUE  = C_BLUE
GRADIENT_ORG   = C_ORG
GRADIENT_GREEN = C_GREEN
GRADIENT_RED   = C_RED
GRADIENT_GOLD  = C_GOLD
GRADIENT_CYAN  = C_CYAN
GRADIENT_DARK  = C_BG2


APP_STYLE = f"""
QWidget {{ background:transparent; color:{C_TEXT};
           font-family:'Segoe UI Variable','Segoe UI',sans-serif; font-size:13px; }}
QMainWindow {{ background:transparent; }}
QToolTip {{ background:{C_BG3}; color:{C_TEXT}; border:none;
            padding:6px 8px; font-size:11px; border-radius:{R_CTRL}; }}
QTabWidget {{ background:transparent; }}
QTabWidget::pane {{ border:none; background:transparent; border-radius:{R_CARD}; }}
QTabBar::tab {{ background:{C_BG}; color:{C_MUTE};
                padding:11px 18px; min-height:24px; border:none;
                font-size:11px; font-weight:650;
                border-radius:{R_CTRL}; margin-right:6px; }}
QTabBar::tab:selected {{ background:{C_BG2}; color:{C_BLUE}; }}
QTabBar::tab:hover:!selected {{ color:{C_TEXT}; background:{C_BG3}; }}
QLineEdit, QComboBox {{ background:{C_BG3}; color:{C_TEXT};
                        border:1px solid {C_GLASS}; border-radius:{R_CTRL};
                        padding:9px 12px; font-size:11px; }}
QLineEdit:focus, QComboBox:focus {{ border:1px solid {C_BLUE};
                                     background:{C_BG3}; outline:none; }}
QComboBox::drop-down {{ border:none; padding-right:8px; }}
QComboBox QAbstractItemView {{ background:{C_BG3}; color:{C_TEXT};
                               selection-background-color:{C_BLUE}; outline:none;
                               padding:2px; border-radius:{R_CTRL}; }}
QTextEdit {{ background:{C_BG3}; color:{C_MUTE}; border:none;
             font-family:'Consolas','Courier New',monospace; font-size:9px;
             border-radius:{R_CTRL}; padding:4px; }}
QPlainTextEdit {{ background:{C_BG3}; color:{C_MUTE}; border:none;
                  border-radius:{R_CTRL}; padding:4px; }}
QScrollBar:vertical {{ background:transparent; width:6px; border:none; margin:0; }}
QScrollBar::handle:vertical {{ background:{C_BG3}; border-radius:3px; min-height:24px; }}
QScrollBar::handle:vertical:hover {{ background:{C_MUTE}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background:transparent; }}
QCheckBox {{ color:{C_TEXT}; font-size:11px; spacing:10px; }}
QCheckBox::indicator {{ width:16px; height:16px; border-radius:{R_CTRL};
                        border:1px solid {C_GLASS_HOVER}; background:{C_BG3}; }}
QCheckBox::indicator:checked {{ background:{C_BLUE}; border:1px solid {C_BLUE}; }}
QCheckBox::indicator:hover {{ border:1px solid {C_BLUE}; }}
QScrollArea {{ background:transparent; border:none; }}
QScrollArea > QWidget > QWidget {{ background:transparent; }}
QProgressBar {{ border:none; background:{C_BG3}; border-radius:{R_CTRL}; height:6px; }}
QProgressBar::chunk {{ background:{C_GREEN}; border-radius:{R_CTRL}; }}
QSlider::groove:horizontal {{ background:{C_BG3}; border-radius:{R_CTRL}; height:6px; }}
QSlider::sub-page:horizontal {{ background:{C_BLUE}; border-radius:{R_CTRL}; height:6px; }}
QSlider::handle:horizontal {{ background:{C_TEXT}; border-radius:7px; width:14px; height:14px;
                               margin:-4px 0; border:2px solid {C_BG3}; }}
QSlider::handle:horizontal:hover {{ background:{C_BLUE}; }}
QMenu {{ background:{C_BG2}; border:1px solid {C_GLASS}; border-radius:{R_CTRL}; padding:4px; }}
QMenu::item {{ padding:8px 16px; border-radius:{R_CTRL}; font-size:11px; }}
QMenu::item:selected {{ background:{C_BG3}; color:{C_TEXT}; }}
QMenu::separator {{ height:1px; background:{C_GLASS}; margin:4px 8px; }}
"""


def card(parent=None, bg=C_BG2, border=False, glow=False):
    """Carte de contenu avec contraste doux et bordure discrète."""
    f = QFrame(parent)
    f.setObjectName(f"BakkyCard{id(f)}")
    extras = ""
    if border:
        extras += f";border:1px solid {C_GLASS_HOVER}"
    if glow:
        extras += f";border-left:3px solid {C_BLUE}"
    f.setStyleSheet(
        f"QFrame#{f.objectName()}{{background:{bg};border:none;"
        f"border-radius:{R_CARD};{extras}}}"
    )
    return f


def lbl(text, color=C_MUTE, size=9, bold=False, parent=None):
    """Label moderne avec meilleur rendu typographique."""
    w = QLabel(text, parent)
    weight = "700" if bold else "500"
    w.setStyleSheet(f"color:{color};font-size:{size}px;font-weight:{weight};"
                    f"background:transparent;")
    return w


def shade(color: str, factor: float) -> str:
    """Éclaircit (factor > 1) ou assombrit (factor < 1) une couleur #rrggbb.

    Remplace l'ancienne concaténation d'alpha (« #rrggbb » + « dd ») : Qt lit
    une couleur à 8 chiffres comme #AARRGGBB, ce qui décalait les composantes
    et donnait une teinte imprévisible."""
    if not isinstance(color, str) or not color.startswith("#") or len(color) != 7:
        return color
    try:
        r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        return color
    r, g, b = (max(0, min(255, int(v * factor))) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def btn(text, bg=C_BG3, fg=C_TEXT, size=10, bold=True, parent=None):
    """Bouton plat : l'état survolé éclaircit le fond, sans bordure ni halo."""
    w = QPushButton(text, parent)
    w.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
    weight = "700" if bold else "500"
    w.setStyleSheet(f"""
        QPushButton{{background:{bg};color:{fg};border:1px solid {C_GLASS};border-radius:{R_CTRL};
                     padding:8px 14px;font-size:{size}px;font-weight:{weight};
                     letter-spacing:0.5px;}}
        QPushButton:hover{{background:{shade(bg, 1.35)};}}
        QPushButton:pressed{{background:{shade(bg, 0.85)};}}
    """)
    return w


def hsep(parent=None, color=None):
    """Séparateur horizontal subtil."""
    s = QFrame(parent)
    s.setFrameShape(QFrame.Shape.HLine)
    s.setFixedHeight(1)
    s.setStyleSheet(f"background:{color or C_GLASS};border:none;")
    return s


def stat_block(label, value, color=C_TEXT, size_label=8, size_value=24):
    """Bloc statistique : label + grande valeur, centré."""
    w = QFrame()
    w.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    w.setStyleSheet("background:transparent;")
    v = QVBoxLayout(w)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(1)
    l = QLabel(label.upper())
    l.setAlignment(Qt.AlignmentFlag.AlignCenter)
    l.setStyleSheet(f"color:{C_MUTE};font-size:{size_label}px;font-weight:600;"
                    f"letter-spacing:2px;background:transparent;")
    val = QLabel(str(value))
    val.setAlignment(Qt.AlignmentFlag.AlignCenter)
    val.setStyleSheet(f"color:{color};font-size:{size_value}px;font-weight:800;"
                      f"background:transparent;")
    v.addWidget(l)
    v.addWidget(val)
    return w


def stat_tile(icon, label, value, color=C_GREEN, parent=None, icon_size=20,
              value_size=17, tile_size=56):
    """Tuile de statistique avec pictogramme et valeur lisible."""
    f = QFrame(parent)
    f.setObjectName(f"StatTile{id(f)}")
    f.setStyleSheet(
        f"QFrame#{f.objectName()}{{background:{C_BG2};border:1px solid {C_GLASS};"
        f"border-radius:{R_CARD};}}")
    h = QHBoxLayout(f)
    h.setContentsMargins(12, 9, 12, 9)
    h.setSpacing(10)

    badge = QLabel(icon)
    badge.setFixedSize(tile_size - 8, tile_size - 8)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setStyleSheet(
        f"background:{color};color:#FFFFFF;font-size:{icon_size}px;"
        f"font-weight:800;border:none;border-radius:12px;")
    h.addWidget(badge)

    box = QVBoxLayout()
    box.setContentsMargins(0, 0, 0, 0)
    box.setSpacing(1)
    lab = QLabel(str(label).upper())
    lab.setStyleSheet(f"color:{C_MUTE};font-size:9px;font-weight:600;"
                      f"letter-spacing:1.2px;background:transparent;")
    val = QLabel(str(value))
    val.setStyleSheet(f"color:{C_TEXT};font-size:{value_size}px;font-weight:800;"
                      f"background:transparent;")
    box.addWidget(lab)
    box.addWidget(val)
    h.addLayout(box)
    h.addStretch()

    # Conservés pour permettre une mise à jour ultérieure des valeurs
    f.value_label = val
    f.label_label = lab
    f.icon_label = badge
    return f


def gradient_btn(text, gradient="blue", size=10, parent=None):
    """Bouton d'accentuation. Les « dégradés » sont désormais des aplats."""
    grad_map = {
        "blue": GRADIENT_BLUE,
        "orange": GRADIENT_ORG,
        "green": GRADIENT_GREEN,
        "red": GRADIENT_RED,
        "gold": GRADIENT_GOLD,
        "cyan": GRADIENT_CYAN,
        "dark": GRADIENT_DARK,
    }
    bg = grad_map.get(gradient, GRADIENT_BLUE)
    # Texte noir sur les aplats clairs : bien plus lisible que du blanc.
    fg = "#000000" if gradient in ("gold", "green", "orange") else C_TEXT
    return btn(text, bg=bg, fg=fg, size=size, parent=parent)


def glass_card(parent=None):
    """Carte légèrement éclaircie, utilisée en survol ou en surcouche."""
    f = QFrame(parent)
    f.setObjectName(f"GlassCard{id(f)}")
    f.setStyleSheet(f"""
        QFrame#{f.objectName()}{{background:{C_BG3};
                border:1px solid {C_GLASS};
                border-radius:{R_CARD};}}
    """)
    return f
