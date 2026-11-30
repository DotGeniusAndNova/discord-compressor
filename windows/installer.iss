; Discord Compressor — Windows installer (Inno Setup 6).
; Built by GitHub Actions after PyInstaller: see
; .github/workflows/build-windows.yml. Installs the one-dir bundle
; (Discord Compressor.exe + discord-compress.exe + _internal/) into
; Program Files, adds Start menu + optional desktop icons, and
; registers the uninstaller in Control Panel. It also adds a
; right-click "Compress for Discord" verb for videos and photos
; (HKCU SystemFileAssociations, optional task, removed on uninstall).
; Taskbar pinning is a user action — Windows does not let an installer
; pin for you — but the app sets an explicit AppUserModelID, so
; right-click → Pin to taskbar works once it is running.
;
; Paths below are relative to this script's folder (windows/), so
; ..\dist is the PyInstaller output and ..\gui is the icon source.
; The workflow generates gui/icon.ico before compiling this.

#define MyAppName "Discord Compressor"
#define MyAppVersion "1.5.2"
#define MyAppPublisher "DotGeniusAndNova"
#define MyAppExeName "Discord Compressor.exe"

[Setup]
AppId={{C5C1B08B-7950-456D-9B3E-2CF74BAD4EAF}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=auto
OutputDir=..\dist
OutputBaseFilename=DiscordCompressorSetup-{#MyAppVersion}
SetupIconFile=..\gui\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

; Every sentence gets its own unique face — no repeats anywhere.
[Messages]
SetupWindowTitle=Discord Compressor Setup!! (=^･ω･^=)
WelcomeLabel1=Welcome to the Discord Compressor setup!! (ΦωΦ)
WelcomeLabel2=This will install Discord Compressor and get you squishing videos under 19 MB! ฅ^•ﻌ•^ฅ
SelectDirLabel3=Pick where I live! (=^･ｪ･^=)
ReadyLabel1=Ready to go!! (≧◡≦)
StatusExtractFiles=Downloading Discord Compressor!! (˶ˆᗜˆ˵)
FinishedHeadingLabel=Download complete! ◝(ᵔᗜᵔ)◜
FinishedLabel=Discord Compressor is installed and ready to squish! (◕ᴗ◕✿)
ButtonFinish=Finish! (ฅ(^ω^)ฅ)
ClickFinish=Click Finish to go compress things! (´｡• ᵕ •｡`)
ConfirmUninstall=Aww, are you sure you want to remove me? (=╥ᆺ╥=)

[Tasks]
Name: "desktopicon"; Description: "Add to desktop (˶>⩊<˶)"; GroupDescription: "{cm:AdditionalIcons}"
Name: "contextmenu"; Description: "Add 'Compress for Discord' to the right-click menu (˶ᵔᵕᵔ˶)"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Discord Compressor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autoprograms}\{#MyAppName}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

; Right-click "Compress for Discord" on videos and photos. Static verb,
; no shell-extension DLL: Explorer launches the app with the file and
; the app auto-starts compressing (argv path, verified). HKCU so it
; lands in the installing user's hive; uninsdeletekey removes the verb
; on uninstall. Multi-select runs the command once per file.
[Registry]
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\video\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\image\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\image\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\image\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu


; Per-extension verbs too: the video/image perceived-type keys above
; did not surface the verb for alex (MP4 in a Parallels shared folder,
; key present in regedit, Explorer restarted). Extension-keyed verbs
; match the file directly instead of via perceived type.
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mp4\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mp4\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mp4\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mkv\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mkv\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mkv\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mov\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mov\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mov\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webm\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webm\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webm\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.avi\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.avi\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.avi\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.m4v\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.m4v\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.m4v\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.wmv\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.wmv\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.wmv\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.flv\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.flv\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.flv\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.ts\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.ts\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.ts\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.m2ts\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.m2ts\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.m2ts\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\CompressForDiscord"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Compress for Discord"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\CompressForDiscord"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyAppExeName},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\CompressForDiscord\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu

; Open With fallback (alex's own fallback idea): registers the app as an
; Open With target for the same types. No default association is changed.
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "Discord Compressor"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\shell\open\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".mp4"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".mkv"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".mov"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".webm"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".avi"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".m4v"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".wmv"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".flv"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".ts"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".m2ts"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".jpg"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".jpeg"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".png"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".webp"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".bmp"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".tif"; ValueData: ""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".tiff"; ValueData: ""; Tasks: contextmenu
[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Open Discord Compressor now! (=♡ω♡=)"; Flags: nowait postinstall skipifsilent runasoriginaluser
