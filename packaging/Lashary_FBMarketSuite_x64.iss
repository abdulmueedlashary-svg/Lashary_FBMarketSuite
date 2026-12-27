#define AppName "Lashary FBMarketSuite"
#ifndef AppVersion
  #define AppVersion GetEnv("LASHARY_INSTALLER_VERSION")
  #ifndef AppVersion
    #define AppVersion "1.5.0"
  #endif
#endif
#define AppPublisher "Abdul Mueed Lashary & Aswad Ammar Lashary"
#define AppExeName "Lashary FBMarketSuite.exe"

#ifdef TestMode
  #define InstallDirectory "{localappdata}\Programs\Lashary FBMarketSuite Installer Test"
  #define InstallPrivileges "lowest"
  #define InstallerFilename "Lashary_FBMarketSuite_v1.5_x64_Setup_TEST"
#else
  #define InstallDirectory "{autopf}\Lashary FBMarket Suite"
  #define InstallPrivileges "admin"
  #define InstallerFilename "Lashary_FBMarketSuite_v1.5_x64_Setup"
#endif

[Setup]
AppId={{5E27ED8F-A14C-4801-8B71-A38BB998AE0D}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} v{#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://www.facebook.com/share/1EmAZzWMvn/
AppSupportURL=https://wa.me/923347881924
AppUpdatesURL=https://www.youtube.com/@usa_marketplace_expert
DefaultDirName={#InstallDirectory}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired={#InstallPrivileges}
SetupArchitecture=x64
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist\installer
OutputBaseFilename={#InstallerFilename}
SetupIconFile=..\src\fbmarketsuite\assets\app_icon_final.ico
WizardSmallImageFile=..\src\fbmarketsuite\assets\app_icon_final.png
WizardSmallImageBackColor=#F3F7FF
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=110
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} 64-bit Installer
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: checkedonce

[Files]
Source: "..\dist\Lashary FBMarketSuite\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch {#AppName}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
function InitializeSetup(): Boolean;
begin
  Result := IsWin64;
  if not Result then
    MsgBox('{#AppName} requires 64-bit Windows 10 or Windows 11.', mbError, MB_OK);
end;
