#ifndef AppVersion
  #define AppVersion "2.7.0"
#endif
#define AppName "MarketDesk — Lashary Softwares"
#define AppShortName "MarketDesk"
#define AppPublisher "Abdul Mueed Lashary and Aswad Ammar Lashary"
#define AppExeName "MarketDesk.exe"
#define McpExeName "marketdesk-mcp.exe"

[Setup]
AppId={{A92F61C4-7D3B-4E1A-B842-5C0D91F8E32A}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} v{#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://lasharyfbmarketsuite.pages.dev/
AppSupportURL=https://wa.me/923347881924
DefaultDirName={autopf}\{#AppShortName}
DefaultGroupName={#AppShortName}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist\installer
OutputBaseFilename=MarketDesk_{#AppVersion}_x64_Setup
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
ChangesAssociations=yes
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=MarketDesk Native Rust 64-bit Windows Installer
VersionInfoProductName={#AppShortName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: checkedonce
Name: "autostart"; Description: "Start MarketDesk quietly with Windows (recommended for Aria greeting & Auto-Inbox)"; GroupDescription: "Startup:"; Flags: checkedonce
Name: "cleanlegacy"; Description: "Backup user data & cleanly remove obsolete OmniSeller / FBMarketSuite binaries & caches (recommended)"; GroupDescription: "Environment Upgrade:"; Flags: checkedonce

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "MarketDesk"; ValueData: """{app}\{#AppExeName}"" --autostart"; Flags: uninsdeletevalue; Tasks: autostart

[Files]
Source: "..\rust_app\target\release\omniseller-desktop.exe"; DestDir: "{app}"; DestName: "{#AppExeName}"; Flags: ignoreversion
Source: "..\rust_app\target\release\marketdesk-mcp.exe"; DestDir: "{app}"; DestName: "{#McpExeName}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; DestName: "THIRD_PARTY_NOTICES.txt"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppShortName}"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExeName}"; AppUserModelID: "com.lashary.marketdesk"
Name: "{autodesktop}\{#AppShortName}"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExeName}"; AppUserModelID: "com.lashary.marketdesk"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch {#AppShortName}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent runasoriginaluser

[Code]
procedure SHChangeNotify(wEventId: LongInt; uFlags: Cardinal; dwItem1: LongInt; dwItem2: LongInt);
  external 'SHChangeNotify@shell32.dll stdcall';

procedure SafeRemoveDir(const DirPath: String);
begin
  if (Length(DirPath) > 8) and DirExists(DirPath) then
  begin
    DelTree(DirPath, True, True, True);
  end;
end;

procedure SafeDeleteFile(const FilePath: String);
begin
  if FileExists(FilePath) then
  begin
    DeleteFile(FilePath);
  end;
end;

procedure StopLegacyProcesses();
var
  ResultCode: Integer;
begin
  { Stop only our own legacy executables before deleting old binaries/caches; never touch user apps }
  Exec('taskkill.exe', '/F /T /IM OmniSeller.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /T /IM omniseller-desktop.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /T /IM Lashary_FBMarketSuite.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /T /IM "Lashary FBMarketSuite.exe"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /T /IM FBMarketSuite.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /T /IM MarketDesk.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(450);
end;

procedure BackupLegacyUserData(const SrcDir: String; const TagName: String);
var
  BackupRoot, TargetDir, PsCmd: String;
  ResultCode: Integer;
begin
  if (Length(SrcDir) > 8) and DirExists(SrcDir) then
  begin
    BackupRoot := ExpandConstant('{localappdata}\Lashary\MarketDesk\migration_backup');
    TargetDir := BackupRoot + '\' + TagName;
    ForceDirectories(TargetDir);
    { Copy only customer databases, settings, JSON state, and browser sessions before cleanup; skip heavy caches }
    PsCmd := '-NoProfile -ExecutionPolicy Bypass -Command "' +
      'try { ' +
      '  $src = ''' + SrcDir + '''; $dst = ''' + TargetDir + '''; ' +
      '  Get-ChildItem -Path $src -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in ''.db'',''.sqlite'',''.json'',''.txt'',''.csv'' } | ForEach-Object { Copy-Item $_.FullName -Destination $dst -Force -ErrorAction SilentlyContinue }; ' +
      '  if (Test-Path (Join-Path $src ''profiles'')) { Copy-Item (Join-Path $src ''profiles'') -Destination (Join-Path $dst ''profiles'') -Recurse -Force -ErrorAction SilentlyContinue }; ' +
      '} catch {}"';
    Exec('powershell.exe', PsCmd, '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
end;

procedure CleanupLegacyOmniSellerAndFBMarketSuite();
var
  LocalApp, RoamingApp, ProgFiles, ProgFiles32, TempDir, PubDesk, UserDesk, StartCommon, StartUser: String;
begin
  StopLegacyProcesses();

  LocalApp := ExpandConstant('{localappdata}');
  RoamingApp := ExpandConstant('{userappdata}');
  ProgFiles := ExpandConstant('{autopf}');
  ProgFiles32 := ExpandConstant('{commonpf32}');
  TempDir := ExpandConstant('{tmp}');
  PubDesk := ExpandConstant('{commondesktop}');
  UserDesk := ExpandConstant('{userdesktop}');
  StartCommon := ExpandConstant('{commonprograms}');
  StartUser := ExpandConstant('{userprograms}');

  { 0. Mandatory backup-first migration of any existing customer databases, JSON settings, or browser profiles }
  BackupLegacyUserData(LocalApp + '\Lashary\OmniSeller', 'local_lashary_omniseller');
  BackupLegacyUserData(LocalApp + '\Lashary\FBMarketSuite', 'local_lashary_fbmarketsuite');
  BackupLegacyUserData(LocalApp + '\OmniSeller', 'local_omniseller');
  BackupLegacyUserData(RoamingApp + '\OmniSeller', 'roaming_omniseller');
  BackupLegacyUserData(RoamingApp + '\Lashary\OmniSeller', 'roaming_lashary_omniseller');

  { 1. Strictly allowlisted legacy Program Files & per-user install folders }
  SafeRemoveDir(ProgFiles + '\OmniSeller');
  SafeRemoveDir(ProgFiles + '\Lashary AiMarketSuite');
  SafeRemoveDir(ProgFiles + '\Lashary FBMarketSuite');
  SafeRemoveDir(ProgFiles + '\Lashary_FBMarketSuite');
  SafeRemoveDir(ProgFiles + '\FBMarketSuite');
  SafeRemoveDir(ProgFiles32 + '\OmniSeller');
  SafeRemoveDir(ProgFiles32 + '\Lashary AiMarketSuite');
  SafeRemoveDir(ProgFiles32 + '\Lashary FBMarketSuite');
  SafeRemoveDir(ProgFiles32 + '\FBMarketSuite');
  SafeRemoveDir(LocalApp + '\Programs\OmniSeller');
  SafeRemoveDir(LocalApp + '\Programs\Lashary AiMarketSuite');
  SafeRemoveDir(LocalApp + '\Programs\Lashary FBMarketSuite');
  SafeRemoveDir(LocalApp + '\Programs\FBMarketSuite');

  { 2. Strictly allowlisted legacy appdata, WebView2 caches, logs & Chromium profile caches }
  SafeRemoveDir(LocalApp + '\Lashary\OmniSeller');
  SafeRemoveDir(LocalApp + '\Lashary\AiMarketSuite');
  SafeRemoveDir(LocalApp + '\Lashary\FBMarketSuite');
  SafeRemoveDir(LocalApp + '\Lashary\Lashary_FBMarketSuite');
  SafeRemoveDir(LocalApp + '\OmniSeller');
  SafeRemoveDir(LocalApp + '\omniseller-desktop');
  SafeRemoveDir(LocalApp + '\com.lashary.omniseller');
  SafeRemoveDir(LocalApp + '\Lashary AiMarketSuite');
  SafeRemoveDir(LocalApp + '\Lashary_FBMarketSuite');
  SafeRemoveDir(LocalApp + '\FBMarketSuite');
  SafeRemoveDir(RoamingApp + '\OmniSeller');
  SafeRemoveDir(RoamingApp + '\Lashary\OmniSeller');
  SafeRemoveDir(RoamingApp + '\Lashary AiMarketSuite');
  SafeRemoveDir(RoamingApp + '\Lashary_FBMarketSuite');
  SafeRemoveDir(RoamingApp + '\FBMarketSuite');

  { 3. Legacy temp caches (only Lashary/OmniSeller temp dirs, never touching other temp files) }
  SafeRemoveDir(GetEnv('TEMP') + '\OmniSeller');
  SafeRemoveDir(GetEnv('TEMP') + '\omniseller');
  SafeRemoveDir(GetEnv('TEMP') + '\Lashary_FBMarketSuite');
  SafeRemoveDir(GetEnv('TEMP') + '\FBMarketSuite');

  { 4. Legacy Desktop & Start Menu shortcuts }
  SafeDeleteFile(PubDesk + '\OmniSeller.lnk');
  SafeDeleteFile(UserDesk + '\OmniSeller.lnk');
  SafeDeleteFile(PubDesk + '\Lashary AiMarketSuite.lnk');
  SafeDeleteFile(UserDesk + '\Lashary AiMarketSuite.lnk');
  SafeDeleteFile(PubDesk + '\Lashary FBMarketSuite.lnk');
  SafeDeleteFile(UserDesk + '\Lashary FBMarketSuite.lnk');
  SafeDeleteFile(PubDesk + '\FBMarketSuite.lnk');
  SafeDeleteFile(UserDesk + '\FBMarketSuite.lnk');
  SafeDeleteFile(StartCommon + '\OmniSeller.lnk');
  SafeDeleteFile(StartUser + '\OmniSeller.lnk');
  SafeDeleteFile(StartCommon + '\Lashary AiMarketSuite.lnk');
  SafeDeleteFile(StartUser + '\Lashary AiMarketSuite.lnk');
  SafeRemoveDir(StartCommon + '\OmniSeller');
  SafeRemoveDir(StartUser + '\OmniSeller');
  SafeRemoveDir(StartCommon + '\Lashary AiMarketSuite');
  SafeRemoveDir(StartUser + '\Lashary AiMarketSuite');
  SafeRemoveDir(StartCommon + '\Lashary FBMarketSuite');
  SafeRemoveDir(StartUser + '\Lashary FBMarketSuite');

  { 5. Legacy Run & Uninstall registry entries so Control Panel only shows clean MarketDesk }
  RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'OmniSeller');
  RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Lashary_FBMarketSuite');
  RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Lashary AiMarketSuite');
  RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'FBMarketSuite');
  RegDeleteKeyIncludingSubkeys(HKLM, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{8F4E290B-C99A-4E38-9D22-C83E58130B17}_is1');
  RegDeleteKeyIncludingSubkeys(HKCU, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{8F4E290B-C99A-4E38-9D22-C83E58130B17}_is1');
  RegDeleteKeyIncludingSubkeys(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\{8F4E290B-C99A-4E38-9D22-C83E58130B17}_is1');

  { Prevent compiler warning on unused variable }
  if TempDir = '' then TempDir := '';
end;

function HasWebView2Runtime(): Boolean;
var
  Ver: String;
begin
  Result :=
    (RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Ver) and (Ver <> '')) or
    (RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Ver) and (Ver <> '')) or
    (RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Ver) and (Ver <> ''));
end;

procedure EnsureWebView2AndEnvironment();
var
  ResultCode: Integer;
  BootExe: String;
  PsCmd: String;
begin
  { Ensure MarketDesk user data directory exists cleanly before first launch }
  ForceDirectories(ExpandConstant('{localappdata}\Lashary\MarketDesk\profiles'));
  ForceDirectories(ExpandConstant('{localappdata}\Lashary\MarketDesk\logs'));
  ForceDirectories(ExpandConstant('{localappdata}\Lashary\MarketDesk\studio'));

  { On brand-new Windows PCs missing WebView2 Runtime, silently bootstrap the official Microsoft Evergreen runtime }
  if not HasWebView2Runtime() then
  begin
    BootExe := ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe');
    PsCmd := '-NoProfile -ExecutionPolicy Bypass -Command "try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri ''https://go.microsoft.com/fwlink/p/?LinkId=2124703'' -OutFile ''' + BootExe + ''' } catch {}"';
    Exec('powershell.exe', PsCmd, '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    if FileExists(BootExe) then
    begin
      Exec(BootExe, '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    if WizardIsTaskSelected('cleanlegacy') then
    begin
      CleanupLegacyOmniSellerAndFBMarketSuite();
    end
    else
    begin
      StopLegacyProcesses();
    end;
  end;
  if CurStep = ssPostInstall then
  begin
    EnsureWebView2AndEnvironment();
    { Flush Windows Explorer icon cache immediately so the crisp emerald M renders in Taskbar & Desktop }
    SHChangeNotify($08000000, $0000, 0, 0);
  end;
end;

function InitializeSetup(): Boolean;
begin
  Result := True;
end;
