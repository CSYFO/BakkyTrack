#define MyAppName "BakkyTrack"
#define MyAppVersion "2.5.8"
#ifndef MyBuildDir
  #define MyBuildDir "dist\BakkyTrack"
#endif
#ifndef MyOutputDir
  #define MyOutputDir "."
#endif
#define MyAppPublisher "Bakky"
#define MyAppURL "https://github.com/bakky"
#define MyAppExeName "BakkyTrack.exe"

[Setup]
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir={#MyOutputDir}
OutputBaseFilename=Setup_BakkyTrack_v{#MyAppVersion}
SetupIconFile=logo.ico
UninstallDisplayIcon={app}\logo.ico
Compression=lzma2/max
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Raccourci sur le Bureau"; GroupDescription: "Icônes supplémentaires:"; Flags: checkedonce

[Files]
; ― Exécutable principal ―
Source: "{#MyBuildDir}\BakkyTrack.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#MyBuildDir}\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs

; ― Fichiers de ressources externes que PyInstaller ne copie pas automatiquement dans le dossier du programme si besoin, mais comme ils sont inclus dans le build.bat via --add-data, ils sont déjà dans _internal. Cependant, si le programme attend ces dossiers dans le répertoire racine de l'application (le dossier de travail "{app}"), on doit aussi copier ces dossiers depuis la source ou depuis la racine (comme all rank, Playlist, themes, overlays) :
Source: "all rank\*"; DestDir: "{app}\all rank"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "Playlist\*"; DestDir: "{app}\Playlist"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "themes\*"; DestDir: "{app}\themes"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "overlays\*"; DestDir: "{app}\overlays"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "gamepad\*"; DestDir: "{app}\gamepad"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "logo.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "logo.png"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\Désinstaller BakkyTrack"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer BakkyTrack"; Flags: nowait postinstall skipifsilent
