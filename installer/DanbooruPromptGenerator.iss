; Inno Setup script to create a Windows installer for Danbooru Prompt Generator
; Build: install Inno Setup (https://jrsoftware.org/isinfo.php) and run via the GUI or use ISCC.exe from the command line.

[Setup]
AppName=Danbooru Prompt Generator
AppVersion=1.0
DefaultDirName={pf}\Danbooru Prompt Generator
DefaultGroupName=Danbooru Prompt Generator
OutputDir=..\installer_output
OutputBaseFilename=DanbooruPromptGeneratorInstaller
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
DisableProgramGroupPage=yes

[Components]
Name: "core"; Description: "Core application files"; Types: full
Name: "docs"; Description: "Documentation (README, PACKAGING)"; Types: full

[Files]
; The EXE produced by PyInstaller
Source: "..\dist\Danbooru Prompt Generator.exe"; DestDir: "{app}"; Flags: ignoreversion; Components: core
; Optional icon and docs (if present)
Source: "..\assets\app.ico"; DestDir: "{app}"; Flags: ignoreversion; Check: FileExists("..\assets\app.ico"); Components: core
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion; Check: FileExists("..\README.md"); Components: docs
Source: "..\PACKAGING.md"; DestDir: "{app}"; Flags: ignoreversion; Check: FileExists("..\PACKAGING.md"); Components: docs
Source: "..\installer\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion; Check: FileExists("..\installer\LICENSE.txt"); Components: docs

[Icons]
Name: "{group}\Danbooru Prompt Generator"; Filename: "{app}\Danbooru Prompt Generator.exe"; IconFilename: "{app}\app.ico"; WorkingDir: "{app}"
Name: "{commondesktop}\Danbooru Prompt Generator"; Filename: "{app}\Danbooru Prompt Generator.exe"; IconFilename: "{app}\app.ico"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "Create a &desktop icon"; GroupDescription: "Additional icons:"; Flags: unchecked

[Run]
Filename: "{app}\Danbooru Prompt Generator.exe"; Description: "Launch Danbooru Prompt Generator"; Flags: nowait postinstall skipifsilent
