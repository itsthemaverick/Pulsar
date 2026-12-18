; Inno Setup 7 script for Pulsar
; Compiled via build.bat or: "C:\Program Files\Inno Setup 7\ISCC.exe" installer\pulsar.iss

#define MyAppName "Pulsar"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Pulsar"
#define MyAppExeName "Pulsar.exe"

[Setup]
AppId={{B7E4A9F1-4D3C-4B8E-9A21-6C5E2D8F1A07}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=..\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
OutputDir=Output
OutputBaseFilename=Pulsar-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern dynamic
ChangesAssociations=yes
CloseApplications=yes
CloseApplicationsFilter=*.exe
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "Start {#MyAppName} automatically when Windows starts (minimized to tray)"; GroupDescription: "Startup:"; Flags: unchecked
Name: "refreshicons"; Description: "Refresh Windows icon cache after installation"; GroupDescription: "Windows Shell:"

[Files]
Source: "..\dist\Pulsar\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{autoprograms}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#MyAppName}"; ValueData: """{app}\{#MyAppExeName}"" --minimized"; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
const
  SHCNE_ASSOCCHANGED = $08000000;
  SHCNE_UPDATEITEM   = $00002000;
  SHCNF_IDLIST       = $0000;
  SHCNF_PATHW        = $0005;

procedure SHChangeNotify(wEventId: Longint; uFlags: LongWord; dwItem1, dwItem2: Longint);
  external 'SHChangeNotify@shell32.dll stdcall';

procedure SHChangeNotifyPath(wEventId: Longint; uFlags: LongWord; dwItem1: string; dwItem2: Longint);
  external 'SHChangeNotify@shell32.dll stdcall';

procedure RefreshWindowsIconCache(const ExtraPaths: array of string);
var
  ResultCode: Integer;
  WinVer: TWindowsVersion;
  Args: string;
  I: Integer;
begin
  // Notify Shell that associations/icons changed
  SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, 0, 0);

  for I := 0 to GetArrayLength(ExtraPaths) - 1 do
  begin
    if (ExtraPaths[I] <> '') and FileExists(ExtraPaths[I]) then
      SHChangeNotifyPath(SHCNE_UPDATEITEM, SHCNF_PATHW, ExtraPaths[I], 0);
  end;

  // Trigger Explorer icon cache refresh via native 64-bit ie4uinit.exe
  GetWindowsVersionEx(WinVer);
  if WinVer.Major >= 10 then
    Args := '-show'
  else
    Args := '-ClearIconCache';

  ExecWithNativeSysDir(ExpandConstant('{sys}\ie4uinit.exe'), Args, '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

procedure StopRunningPulsar();
var
  ResultCode: Integer;
begin
  // Tray-minimized Pulsar ignores WM_CLOSE; stop it cleanly if still running before file replace/delete
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM {#MyAppExeName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

function PrepareToInstall(var NeedsRestart: Boolean): string;
begin
  StopRunningPulsar();
  Result := '';
end;

function InitializeUninstall(): Boolean;
begin
  StopRunningPulsar();
  Result := True;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if WizardIsTaskSelected('refreshicons') then
    begin
      RefreshWindowsIconCache([
        ExpandConstant('{app}\{#MyAppExeName}'),
        ExpandConstant('{autodesktop}\{#MyAppName}.lnk'),
        ExpandConstant('{autoprograms}\{#MyAppName}.lnk')
      ]);
    end
    else
      SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, 0, 0);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RefreshWindowsIconCache(['']);
end;
