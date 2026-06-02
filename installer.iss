[Setup]
AppName=AirToWin
AppVersion=1.0.0
AppPublisher=Gaafheid
DefaultDirName={autopf}\AirToWin
DefaultGroupName=AirToWin
OutputDir=dist
OutputBaseFilename=AirToWin-Setup
Compression=lzma
SolidCompression=yes
UninstallDisplayIcon={app}\AirToWin.exe
PrivilegesRequired=lowest

[Files]
Source: "dist\AirToWin\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; RSA key is bundled if present in the project root
Source: "airplay_private.pem"; DestDir: "{app}"; Flags: ignoreversion; Check: FileExists(ExpandConstant('{src}\airplay_private.pem'))

[Icons]
Name: "{group}\AirToWin"; Filename: "{app}\AirToWin.exe"
Name: "{userstartup}\AirToWin"; Filename: "{app}\AirToWin.exe"

[Run]
Filename: "{app}\AirToWin.exe"; Description: "Start AirToWin"; Flags: nowait postinstall skipifsilent
