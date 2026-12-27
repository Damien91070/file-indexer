[Setup]
AppId=FileIndexer
AppName=File Indexer
AppVersion=2.4.14
DefaultDirName={localappdata}\Programs\FileIndexer
DefaultGroupName=File Indexer
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
OutputDir=release
OutputBaseFilename=FileIndexer-Setup-v2.4.14-x64
SetupIconFile=file-indexer.ico
WizardImageFile=wizard.bmp
WizardSmallImageFile=wizard-small.bmp
VersionInfoVersion=2.4.14.0
VersionInfoDescription=File Indexer Setup
AppPublisher=File Indexer
AppPublisherURL=https://github.com/Damien91070/file-indexer
UninstallDisplayIcon={app}\FileIndexer.exe
MinVersion=10.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
AppMutex=Local\FileIndexerApplication
CloseApplications=yes
RestartApplications=no
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
[CustomMessages]
english.LaunchFileIndexer=Launch File Indexer
french.LaunchFileIndexer=Lancer File Indexer
[Files]
Source: "dist\FileIndexer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked
[Icons]
Name: "{group}\File Indexer"; Filename: "{app}\FileIndexer.exe"
Name: "{autodesktop}\File Indexer"; Filename: "{app}\FileIndexer.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\FileIndexer.exe"; Description: "{cm:LaunchFileIndexer}"; Flags: nowait postinstall skipifsilent runasoriginaluser
