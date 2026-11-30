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

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Open Discord Compressor now! (=♡ω♡=)"; Flags: nowait postinstall skipifsilent runasoriginaluser
