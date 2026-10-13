@echo off
cd /d "%~dp0"

echo ===================================
echo  Build BakkyTrack (onedir) - version definie dans version.py
echo ===================================
echo.

REM --- Verifications pre-build ---
if not exist "main.py" (
  echo [ERREUR] main.py introuvable. Lancez ce script depuis la racine du projet.
  pause
  exit /b 1
)
if not exist "logo.ico" (
  echo [ERREUR] logo.ico manquant !
  pause
  exit /b 1
)
if not exist "logo.png" (
  echo [ERREUR] logo.png manquant !
  pause
  exit /b 1
)
for %%D in ("all rank" Playlist themes overlays gamepad rlapi-py-main) do (
  if not exist "%%~D" (
    echo [ERREUR] Dossier manquant : %%~D
    pause
    exit /b 1
  )
)

pyinstaller BakkyTrack.spec --clean --noconfirm

IF %ERRORLEVEL% NEQ 0 (
  echo.
  echo [ERREUR] Build echoue !
  pause
  exit /b 1
)

echo.
echo Copie des ressources vers dist\BakkyTrack\ ...
for %%D in ("all rank" Playlist themes overlays gamepad) do (
  xcopy /E /I /Y "%%~D" "dist\BakkyTrack\%%~D\" >nul
)
copy /Y logo.ico "dist\BakkyTrack\" >nul
copy /Y logo.png "dist\BakkyTrack\" >nul

if not exist "dist\BakkyTrack\BakkyTrack.exe" (
  echo [ERREUR] dist\BakkyTrack\BakkyTrack.exe introuvable apres le build.
  pause
  exit /b 1
)

echo.
echo [OK] Build termine : dist\BakkyTrack\BakkyTrack.exe

REM Rafraichir le cache d'icones sans tuer explorer
ie4uinit.exe -ClearIconCache

pause
