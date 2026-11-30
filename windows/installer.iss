; Discord Compressor — Windows installer (Inno Setup 6).
; Built by GitHub Actions after PyInstaller: see
; .github/workflows/build-windows.yml. Installs the one-dir bundle
; (Discord Compressor.exe + discord-compress.exe + _internal/) into
; Program Files, adds Start menu + optional desktop icons, and
; registers the uninstaller in Control Panel. Taskbar pinning is a
; user action — Windows does not let an installer pin for you — but
; the app sets an explicit AppUserModelID, so right-click → Pin to
; taskbar works once it is running.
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

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Discord Compressor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autoprograms}\{#MyAppName}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
