"""ui/tutorial.py — Page « Tutoriel » : mise en route et rappel des fonctions.

Contenu statique : aucune dépendance aux services, la page reste affichable
même si Rocket League n'est pas lancé.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame

from style import (
    C_BG2, C_BG3, C_TEXT, C_MUTE, C_ORG, C_BLUE, C_GREEN, C_RED, C_GOLD,
    C_CYAN, card, lbl, hsep, R_CTRL,
)

# (numéro, titre, détail) — l'ordre est celui d'une première installation.
_STEPS = [
    ("1", "Lancer BakkyTrack",
     "Aucun plugin à installer : Rocket League sait exporter ses statistiques "
     "nativement. BakkyTrack active cette option pour toi au démarrage, en "
     "écrivant le fichier TAGame\\Config\\DefaultStatsAPI.ini."),
    ("2", "Démarrer Rocket League",
     "Si le jeu tournait déjà pendant la configuration, ferme-le et relance-le : "
     "il ne lit ce fichier qu'à son démarrage. Le point en haut à droite passe "
     "alors au vert et affiche « StatsAPI connecté »."),
    ("3", "Passer en entraînement libre",
     "Une fois en partie, BakkyTrack reconnaît ton compte tout seul et va "
     "chercher ton MMR. Rien à saisir : le pseudo dans les Paramètres ne sert "
     "que si la détection automatique échoue."),
    ("4", "Jouer",
     "Victoires, défaites, série et MMR se mettent à jour automatiquement à la "
     "fin de chaque match. Les boutons + et − servent à corriger à la main si "
     "un résultat a été mal détecté."),
]

_FEATURES = [
    ("🖥", "Overlays de bureau", C_BLUE,
     "Affiche tes stats par-dessus le jeu. Choisis un format dans "
     "Overlay & Auto, puis déplace la fenêtre où tu veux."),
    ("🎮", "Overlay manette", C_GREEN,
     "Montre les entrées de ta manette en direct — pratique en stream. "
     "PS5, PS4, Xbox ou mode minimaliste, avec teinte réglable."),
    ("⌨", "Overlay joueurs (F7)", C_ORG,
     "Affiche le MMR et le rang de tous les joueurs de la partie. "
     "Maintiens la touche configurée pour l'afficher en jeu."),
    ("⚡", "Automatisations", C_GOLD,
     "Rejouer, aller en freeplay ou envoyer « gg » automatiquement après un "
     "match. Chaque action a son délai réglable."),
    ("🎥", "Mode streamer", C_RED,
     "Masque les informations sensibles et coupe le son de Rocket League "
     "hors partie. Les overlays restent capturables par OBS."),
    ("🔗", "OBS & Discord", C_CYAN,
     "Change de scène OBS entre lobby et match, et envoie le résultat de "
     "chaque partie sur un webhook Discord."),
]

_FAQ = [
    ("Le point reste rouge / « Déconnecté »",
     "Rocket League doit être lancé. Si c'est le cas, relance le jeu : le "
     "fichier DefaultStatsAPI.ini n'est lu qu'au démarrage. Vérifie ensuite le "
     "port dans Stats → Connexion StatsAPI (49123 par défaut)."),
    ("Mon MMR ne s'affiche pas",
     "Passe en entraînement libre : c'est là que la détection de compte est la "
     "plus fiable. Si elle échoue, renseigne ton pseudo dans Paramètres — sur "
     "Steam, il faut le Steam ID 64 bits, pas le pseudo affiché."),
    ("Un adversaire affiche [?]",
     "Son profil est privé ou introuvable sur tracker.gg. BakkyTrack essaie "
     "alors son serveur, qui ne donne ni le peak ni la détection de smurf."),
    ("Où sont les journaux ?",
     "Dans %LOCALAPPDATA%\\BakkyTrack\\logs. Utile à joindre en cas de souci."),
]


def _step_row(num, title, detail):
    row = QFrame()
    row.setStyleSheet("background:transparent;")
    h = QHBoxLayout(row)
    h.setContentsMargins(0, 6, 0, 6)
    h.setSpacing(14)

    badge = QLabel(num)
    badge.setFixedSize(30, 30)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setStyleSheet(f"background:{C_ORG};color:#000000;font-size:13px;"
                        f"font-weight:900;border-radius:15px;")
    h.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)

    box = QVBoxLayout()
    box.setSpacing(3)
    t = QLabel(title)
    t.setStyleSheet(f"color:{C_TEXT};font-size:12px;font-weight:700;"
                    f"background:transparent;")
    d = QLabel(detail)
    d.setWordWrap(True)
    d.setStyleSheet(f"color:{C_MUTE};font-size:10px;background:transparent;")
    box.addWidget(t)
    box.addWidget(d)
    h.addLayout(box, 1)
    return row


def _feature_row(icon, title, color, detail):
    row = QFrame()
    row.setStyleSheet("background:transparent;")
    h = QHBoxLayout(row)
    h.setContentsMargins(0, 6, 0, 6)
    h.setSpacing(14)

    badge = QLabel(icon)
    badge.setFixedSize(34, 34)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setStyleSheet(f"background:{color};color:#000000;font-size:15px;"
                        f"border-radius:{R_CTRL};")
    h.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)

    box = QVBoxLayout()
    box.setSpacing(3)
    t = QLabel(title)
    t.setStyleSheet(f"color:{C_TEXT};font-size:12px;font-weight:700;"
                    f"background:transparent;")
    d = QLabel(detail)
    d.setWordWrap(True)
    d.setStyleSheet(f"color:{C_MUTE};font-size:10px;background:transparent;")
    box.addWidget(t)
    box.addWidget(d)
    h.addLayout(box, 1)
    return row


class TutorialTab(QWidget):
    """Page d'aide : démarrage, fonctionnalités, questions fréquentes."""

    def __init__(self, app_ref=None):
        super().__init__()
        self.app = app_ref
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 24)
        root.setSpacing(14)

        intro = card()
        il = QVBoxLayout(intro)
        il.setContentsMargins(16, 14, 16, 14)
        il.setSpacing(4)
        title = QLabel("Bienvenue sur BakkyTrack")
        title.setStyleSheet(f"color:{C_TEXT};font-size:16px;font-weight:800;"
                            f"background:transparent;")
        sub = QLabel("Suivi de MMR, de sessions et d'adversaires pour Rocket League.")
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color:{C_MUTE};font-size:11px;background:transparent;")
        il.addWidget(title)
        il.addWidget(sub)
        root.addWidget(intro)

        # ── Mise en route ────────────────────────────────────────────────
        root.addWidget(lbl("MISE EN ROUTE", C_BLUE, 9, True))
        steps = card()
        sl = QVBoxLayout(steps)
        sl.setContentsMargins(16, 10, 16, 12)
        sl.setSpacing(0)
        for i, (num, t, d) in enumerate(_STEPS):
            if i:
                sl.addWidget(hsep())
            sl.addWidget(_step_row(num, t, d))
        root.addWidget(steps)

        # ── Fonctionnalités ──────────────────────────────────────────────
        root.addWidget(lbl("FONCTIONNALITÉS", C_BLUE, 9, True))
        feats = card()
        fl = QVBoxLayout(feats)
        fl.setContentsMargins(16, 10, 16, 12)
        fl.setSpacing(0)
        for i, (icon, t, color, d) in enumerate(_FEATURES):
            if i:
                fl.addWidget(hsep())
            fl.addWidget(_feature_row(icon, t, color, d))
        root.addWidget(feats)

        # ── Questions fréquentes ─────────────────────────────────────────
        root.addWidget(lbl("QUESTIONS FRÉQUENTES", C_BLUE, 9, True))
        faq = card()
        ql = QVBoxLayout(faq)
        ql.setContentsMargins(16, 10, 16, 12)
        ql.setSpacing(0)
        for i, (q, a) in enumerate(_FAQ):
            if i:
                ql.addWidget(hsep())
            box = QVBoxLayout()
            box.setContentsMargins(0, 6, 0, 6)
            box.setSpacing(3)
            qq = QLabel(q)
            qq.setWordWrap(True)
            qq.setStyleSheet(f"color:{C_TEXT};font-size:11px;font-weight:700;"
                             f"background:transparent;")
            aa = QLabel(a)
            aa.setWordWrap(True)
            aa.setStyleSheet(f"color:{C_MUTE};font-size:10px;background:transparent;")
            box.addWidget(qq)
            box.addWidget(aa)
            ql.addLayout(box)
        root.addWidget(faq)

        root.addStretch()
