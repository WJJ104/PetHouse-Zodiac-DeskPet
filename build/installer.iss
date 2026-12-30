; Inno Setup 6 脚本：生成 Windows 10/11 可安装的 Setup.exe
; 编译：ISCC.exe build\installer.iss   （或运行 build\build.bat 自动调用）
; 本文件为 UTF-8 with BOM，Inno Setup 6 可正确读取中文
#define MyAppName "打卡小宠屋"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "PetHouse Studio"
#define MyAppExeName "PetHouse.exe"

[Setup]
AppId={{C1F3B7A2-9D64-4E18-8A35-2B7E5F60D911}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\PetHouse
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\release
OutputBaseFilename=PetHouse_Setup_{#MyAppVersion}
SetupIconFile=..\resources\icons\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
WelcomeLabel1=欢迎使用 [name] 安装向导
WelcomeLabel2=这将在你的电脑上安装 [name/ver]。%n%n精致可爱的桌面宠物 + 简洁的任务与专注工具，全部数据保存在本机，无需联网。

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务"; Flags: unchecked
Name: "startupicon"; Description: "开机自动启动（可在 Windows 任务管理器里关闭）"; GroupDescription: "附加任务"; Flags: unchecked

[Files]
Source: "..\dist\PetHouse\*"; DestDir: "{app}"; Flags: ignoreversion recursedirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "立即启动 打卡小宠屋"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\resources"
