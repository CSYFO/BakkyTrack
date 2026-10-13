# -*- mode: python ; coding: utf-8 -*-
import os


a = Analysis(
    ['main.py'],
    pathex=['rlapi-py-main'],
    binaries=[],
    datas=[('all rank', 'all rank'), ('Playlist', 'Playlist'), ('themes', 'themes'), ('overlays', 'overlays'), ('gamepad', 'gamepad'), ('logo.png', '.'), ('logo.ico', '.'), ('rlapi-py-main/rlapi', 'rlapi')],
    hiddenimports=[
        'PyQt6.QtSvg',
        'httpx',
        'websockets',
        'certifi',
        'pygame',
        # pycaw lit session.Process.name() → psutil est requis au runtime
        # même si aucun fichier du projet ne l'importe directement.
        'psutil',
    ],
    # NE PAS exclure : psutil (dépendance runtime de pycaw), httpx et websockets
    # (utilisés par rlapi.egs, cf. utils.py), certifi (contexte SSL).
    excludes=[
        'tkinter', 'matplotlib', 'numpy', 'PIL', '_pytest', 'pytest', 'unittest',
        # cv2 est tiré par pyautogui → pyscreeze en import optionnel, mais aucun
        # fichier du projet ne l'importe et numpy est déjà exclu (il ne pourrait
        # donc même pas se charger). ~99 Mo de poids mort.
        'cv2',
        # L'overlay manette est désormais rendu par ui/controller_render.py
        # (QPainter + QSvgRenderer) : plus aucun moteur web n'est nécessaire.
        'PyQt6.QtWebEngineWidgets', 'PyQt6.QtWebEngineCore',
        'PyQt6.QtWebEngineQuick', 'PyQt6.QtWebChannel',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    noarchive=False,
    optimize=0,
)

# ── Élagage post-Analysis ────────────────────────────────────────────────
# PyInstaller ramène QtWebEngine dès qu'il voit PyQt6, même sans import. Comme
# l'overlay manette est passé au rendu Qt natif, on retire Chromium en entier :
# la DLL (~196 Mo), ses ressources, ses locales et ses traductions.
def _keep(dest: str) -> bool:
    d = dest.replace('\\', '/').lower()
    b = os.path.basename(d)

    # Chromium : DLL, .pak, snapshots V8, locales, processus externe.
    if 'webengine' in b or 'webengine' in d:
        return False
    if b in ('icudtl.dat', 'v8_context_snapshot.bin', 'v8_context_snapshot.debug.bin'):
        return False
    if b.endswith('.pak'):
        return False

    # Qt6 on Windows resolves its ICU dependency against the system ICU. The
    # build environment also exposes Poppler's ICU DLLs, but those DLLs have
    # the same names with a different ABI and make QtWidgets fail with
    # « procédure spécifiée introuvable » in the portable build. Keep them out
    # of the bundle so the normal Windows ICU is selected, as in the Python
    # installation used by PyQt6.
    if b in ('icuuc.dll', 'icuin.dll') or b.startswith('icudt'):
        return False

    # Pythonwin = l'IDE livré avec pywin32, jamais chargé au runtime.
    if d.startswith('pythonwin/') or '/pythonwin/' in d:
        return False

    return True


a.datas    = [x for x in a.datas    if _keep(x[0])]
a.binaries = [x for x in a.binaries if _keep(x[0])]
# ─────────────────────────────────────────────────────────────────────────

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='BakkyTrack',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['logo.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='BakkyTrack',
)
