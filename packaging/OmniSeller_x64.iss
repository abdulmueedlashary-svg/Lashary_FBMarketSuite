#define AppName "OmniSeller by Lashary Softwares"
#ifndef AppVersion
  #define AppVersion GetEnv("OMNISELLER_INSTALLER_VERSION")
  #ifndef AppVersion
    #define AppVersion "2.0.1"
  #endif
#endif
#define AppPublisher "Abdul Mueed Lashary and Aswad Ammar Lashary"
#define AppExeName "OmniSeller.exe"

#ifdef TestMode
  #define InstallDirectory "{localappdata}\Programs\OmniSeller Installer Test"
  #define InstallPrivileges "lowest"
  #define InstallerFilename "OmniSeller_2.0.1_x64_Setup_Test"
#else
  #define InstallDirectory "{autopf}\OmniSeller"
  #define InstallPrivileges "admin"
  #ifdef UpdateOnly
    #define InstallerFilename "OmniSeller_2.0.1_x64_Update"
  #else
    #define InstallerFilename "OmniSeller_2.0.1_x64_Setup"
  #endif
#endif

[Setup]
#ifdef TestMode
AppId={{CCF811A3-137D-4FA3-A63C-1171587D1766}
#else
AppId={{8F4E290B-C99A-4E38-9D22-C83E58130B17}
#endif
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} v{#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://lasharysoftwares.online/
AppSupportURL=https://wa.me/923347881924
AppUpdatesURL=https://lasharysoftwares.online/
DefaultDirName={#InstallDirectory}
DefaultGroupName=OmniSeller
DisableProgramGroupPage=yes
PrivilegesRequired={#InstallPrivileges}
SetupArchitecture=x64
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist\installer
OutputBaseFilename={#InstallerFilename}
SetupIconFile=app_icon.ico
WizardSmallImageFile=..\flutter_frontend\assets\brand\app_icon.png
WizardSmallImageBackColor=#F5F6F8
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=110
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=OmniSeller 64-bit Windows Installer
VersionInfoProductName=OmniSeller
VersionInfoProductVersion={#AppVersion}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: checkedonce

[Files]
Source: "..\dist\OmniSeller\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\OmniSeller"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExeName}"
Name: "{autodesktop}\OmniSeller"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExeName}"; Tasks: desktopicon

#ifndef UpdateOnly
[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch OmniSeller"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent

#endif

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
function InitializeSetup(): Boolean;
begin
  Result := IsWin64;
  if not Result then
    MsgBox('OmniSeller requires 64-bit Windows 10 or Windows 11.', mbError, MB_OK);
end;

#ifdef UpdateOnly
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  if FileExists(ExpandConstant('{app}\OmniSeller.exe')) then
    Result := ''
  else
    Result := 'Choose the directory of an existing OmniSeller installation or run the full setup.';
end;
#endif
