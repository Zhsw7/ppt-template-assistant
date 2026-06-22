; Inno Setup 脚本：把 PyInstaller one-dir 产物打成可选目录、免管理员的安装包。
; 产物落到项目 output\ppt-app-setup.exe。

#define MyAppName "PPT 模板助手"
#define MyAppVersion "1.0"
#define MyAppExe "ppt-app.exe"
; ISCC /DNOKEY → 不带 key 的版本，安装包单独命名
#ifdef NOKEY
  #define OutBase "ppt-app-nokey-setup"
#else
  #define OutBase "ppt-app-setup"
#endif

[Setup]
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\ppt-app
DefaultGroupName={#MyAppName}
; 按用户安装、免管理员；{autopf} 在此模式下解析到用户可写的 %LocalAppData%\Programs
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=..\output
OutputBaseFilename={#OutBase}
SetupIconFile=app.ico
UninstallDisplayIcon={app}\{#MyAppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; 安装/卸载时若旧版仍在运行：靠互斥锁检测 + Restart Manager 强制关闭，避免“文件被占用”
AppMutex=PPTMate_SingleInstance
CloseApplications=force
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："

[Files]
; PyInstaller one-dir 产物整目录拷入（数据 data-external 不打包，首启自动 seed 生成）
Source: "..\dist\ppt-app\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "立即运行 {#MyAppName}"; Flags: nowait postinstall skipifsilent

; 卸载开始时先强杀仍在跑的进程（含子进程），否则会删不掉自身导致残留
[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /T /IM {#MyAppExe}"; Flags: runhidden; RunOnceId: "KillPptApp"

[Code]
// 安装前兜底：Restart Manager 万一没关掉托盘进程，再用 taskkill 强杀一次
procedure KillRunning;
var rc: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM {#MyAppExe}', '',
       SW_HIDE, ewWaitUntilTerminated, rc);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  KillRunning;
  Result := '';
end;
