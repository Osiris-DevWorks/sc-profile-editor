; Star Citizen Profile Editor Installer Script
; Created with Inno Setup

; Single source of truth: VERSION.TXT at the project root. Update that file
; and re-run the build — every version-stamped field below is derived from it.
#define VersionFile FileOpen(AddBackslash(SourcePath) + "VERSION.TXT")
#define MyAppVersion Trim(FileRead(VersionFile))
#expr FileClose(VersionFile)
#undef VersionFile

#define MyAppName "Star Citizen Profile Editor"
#define MyAppPublisher "Osiris DevWorks, LLC"
#define MyAppURL "https://github.com/Osiris-DevWorks/sc-profile-editor"
; Stable, unversioned exe name (PyInstaller --onedir via scripts/build/build_exe.py)
; so Start Menu / desktop shortcuts survive version updates.
#define MyAppExeName "SCProfileEditor.exe"
#define MyAppBuildDir "dist\SCProfileEditor"

[Setup]
; NOTE: The value of AppId uniquely identifies this application.
AppId={{8F9A7B5C-3D2E-4A1B-9C8D-7E6F5A4B3C2D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=LICENSE
OutputDir=dist
OutputBaseFilename=SCProfileEditor-v{#MyAppVersion}-Setup
SetupIconFile=assets\icon.ico
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[CustomMessages]
SCDirectoryPrompt=Star Citizen Profiles Directory
SCDirectoryPromptDesc=Please specify your Star Citizen profiles directory for quick access to your control profiles.
SCDirectoryDefaultDesc=This is typically located at:
SCDirectoryDefaultPath=C:\Program Files\Roberts Space Industries\StarCitizen\LIVE\USER\Client\0\Controls\Mappings

[InstallDelete]
; Pre-0.10.2 installs shipped a versioned onefile exe next to loose resource
; folders. Remove those so an upgrade leaves exactly one program file.
Type: files; Name: "{app}\SCProfileEditor-v*.exe"
Type: filesandordirs; Name: "{app}\_internal"

[Files]
; The whole PyInstaller onedir output: SCProfileEditor.exe + _internal\ with
; every bundled resource (templates, example profiles, fonts, UNBIND_ALL.xml).
Source: "{#MyAppBuildDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "assets\icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
; In-app auto-update: the app runs this installer with
; /SILENT /NORESTART /SUPPRESSMSGBOXES /AUTOUPDATE=1 (src/utils/app_updater.py)
; and exits. The entry above is skipped on silent runs, so this one reopens
; the app once the upgrade finishes. runasoriginaluser keeps it unelevated.
Filename: "{app}\{#MyAppExeName}"; Flags: nowait runasoriginaluser; Check: IsAutoUpdate

[Code]
function IsAutoUpdate(): Boolean;
begin
  { True when the app's in-app updater started this install (/AUTOUPDATE=1). }
  Result := ExpandConstant('{param:AUTOUPDATE|0}') = '1';
end;

procedure WaitForAppToClose();
var
  Waited: Integer;
begin
  Waited := 0;
  while CheckForMutexes('SCProfileEditorRunning') and (Waited < 30000) do
  begin
    Sleep(250);
    Waited := Waited + 250;
  end;
  if Waited > 0 then
    Log('Waited ' + IntToStr(Waited) + ' ms for SC Profile Editor to close.');
end;

function GetUninstallString(): String;
var
  sUnInstPath: String;
  sUnInstallString: String;
begin
  sUnInstPath := ExpandConstant('Software\Microsoft\Windows\CurrentVersion\Uninstall\{#emit SetupSetting("AppId")}_is1');
  sUnInstallString := '';
  if not RegQueryStringValue(HKLM, sUnInstPath, 'UninstallString', sUnInstallString) then
    RegQueryStringValue(HKCU, sUnInstPath, 'UninstallString', sUnInstallString);
  Result := sUnInstallString;
end;

function IsUpgrade(): Boolean;
begin
  Result := (GetUninstallString() <> '');
end;

function UnInstallOldVersion(): Integer;
var
  sUnInstallString: String;
  iResultCode: Integer;
begin
  // Return Values:
  // 1 - uninstall string is empty
  // 2 - error executing the UnInstallString
  // 3 - successfully executed the UnInstallString

  // default return value
  Result := 0;

  // get the uninstall string of the old app
  sUnInstallString := GetUninstallString();
  if sUnInstallString <> '' then begin
    sUnInstallString := RemoveQuotes(sUnInstallString);
    if Exec(sUnInstallString, '/SILENT /NORESTART /SUPPRESSMSGBOXES','', SW_HIDE, ewWaitUntilTerminated, iResultCode) then
      Result := 3
    else
      Result := 2;
  end else
    Result := 1;
end;

const
  // Where the app's QSettings("SC Tools", "Star Citizen Profile Viewer")
  // lives on Windows (src/utils/settings.py), and the value it reads.
  SettingsRegPath = 'Software\SC Tools\Star Citizen Profile Viewer';
  SCDirValueName = 'sc_profiles_directory';

var
  SCDirectoryPage: TInputDirWizardPage;

procedure SaveSCDirectoryChoice();
var
  SCDirectoryPath: String;
begin
  // A silent run (the in-app updater included) never shows the page, so it
  // must not overwrite the folder the user set in the Config tab.
  if WizardSilent() then
    Exit;
  SCDirectoryPath := Trim(SCDirectoryPage.Values[0]);
  // Only a real folder: on a PC without Star Citizen the page offers the
  // RSI folder, which is worse than the app's own default.
  if (SCDirectoryPath <> '') and DirExists(SCDirectoryPath) then
  begin
    if RegWriteStringValue(HKCU, SettingsRegPath, SCDirValueName, SCDirectoryPath) then
      Log('Saved SC profiles directory: ' + SCDirectoryPath)
    else
      Log('WARNING: could not save SC profiles directory to the registry.');
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep=ssInstall) then
  begin
    if (IsUpgrade()) then
    begin
      UnInstallOldVersion();
    end;
  end;
  // The folder picked on the Star Citizen Profiles page. This used to sit in
  // a CurFinished procedure, which is not an Inno Setup event, so it never ran.
  if (CurStep=ssPostInstall) then
    SaveSCDirectoryChoice();
end;

function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
  UninstallString: String;
  ButtonPressed: Integer;
begin
  Result := True;

  // Check if the application is already installed
  UninstallString := GetUninstallString();
  if UninstallString <> '' then
  begin
    // The in-app updater exits right after starting Setup. Wait (up to 30 s)
    // for it to close, by the mutex it holds while running (src/main.py), so
    // the old version is never uninstalled while its files are still open.
    if IsAutoUpdate() then
      WaitForAppToClose();

    // Show custom dialog with three options. SuppressibleMsgBox so a
    // /SUPPRESSMSGBOXES run (the in-app updater) takes YES (upgrade) instead
    // of stopping on a box nobody can see.
    ButtonPressed := SuppressibleMsgBox('Star Citizen Profile Editor is already installed.' + #13#10 + #13#10 +
                            'Choose an option:' + #13#10 +
                            '  - Click YES to uninstall the old version and install this new version' + #13#10 +
                            '  - Click NO to uninstall the old version only (without installing)' + #13#10 +
                            '  - Click CANCEL to exit without making any changes',
                            mbConfirmation, MB_YESNOCANCEL, IDYES);

    case ButtonPressed of
      IDYES: begin
        // Continue with upgrade (uninstall old, then install new)
        Result := True;
      end;
      IDNO: begin
        // Uninstall only, without installing new version
        UninstallString := RemoveQuotes(UninstallString);
        Exec(UninstallString, '/SILENT /NORESTART /SUPPRESSMSGBOXES','', SW_HIDE, ewWaitUntilTerminated, ResultCode);
        Result := False;
      end;
      IDCANCEL: begin
        // Cancel installation
        Result := False;
      end;
    end;
  end;
end;

procedure InitializeWizard();
var
  DefaultPath: String;
begin
  // Create custom page for Star Citizen directory selection.
  // An upgrade offers the folder already saved in the app's settings.
  if not RegQueryStringValue(HKCU, SettingsRegPath, SCDirValueName, DefaultPath) then
    DefaultPath := '';
  if DefaultPath <> '' then
    Log('Offering the saved SC profiles directory: ' + DefaultPath)
  else if DirExists('C:\Program Files\Roberts Space Industries\StarCitizen\LIVE\USER\Client\0\Controls\Mappings') then
    DefaultPath := 'C:\Program Files\Roberts Space Industries\StarCitizen\LIVE\USER\Client\0\Controls\Mappings'
  else
    DefaultPath := 'C:\Program Files\Roberts Space Industries';

  SCDirectoryPage := CreateInputDirPage(
    wpSelectTasks,
    ExpandConstant('{cm:SCDirectoryPrompt}'),
    ExpandConstant('{cm:SCDirectoryPromptDesc}'),
    ExpandConstant('{cm:SCDirectoryDefaultDesc}' + #13#10 + '{cm:SCDirectoryDefaultPath}'),
    False,
    'Star Citizen Profiles'
  );

  SCDirectoryPage.Add('');
  SCDirectoryPage.Values[0] := DefaultPath;
end;

procedure CurInstallProgressChanged(CurProgress, MaxProgress: Integer);
begin
  // Empty - just to satisfy the syntax
end;
