# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec：one-dir 打包 PPT 模板助手（入口 backend/app_launcher.py）
import os
from PyInstaller.utils.hooks import collect_all

ROOT = os.path.dirname(SPECPATH)          # SPECPATH = packaging/ → ROOT = 项目根
BACKEND = os.path.join(ROOT, "backend")

# PPT_NO_KEY=1 → 不打包 data-seed/config（即不内置 API Key），只打模板，
# 首启让用户自己在「设置」里填 key。供 build.py --no-key 使用。
NO_KEY = os.environ.get("PPT_NO_KEY") == "1"

# 随包只读资源：seed（首启复制到 exe 旁 data-external）、前端 dist、exe/托盘图标
datas = [
    (os.path.join(ROOT, "frontend", "dist"), "frontend_dist"),
    (os.path.join(SPECPATH, "app.ico"), "."),
]
if NO_KEY:
    # 只带模板，不带含 key 的 config
    datas.append((os.path.join(BACKEND, "data-seed", "templates"), "data-seed/templates"))
else:
    datas.append((os.path.join(BACKEND, "data-seed"), "data-seed"))
binaries = []
hiddenimports = [
    # uvicorn 的协议/事件循环运行时动态导入，静态分析易漏
    "uvicorn.loops.auto", "uvicorn.loops.asyncio",
    "uvicorn.protocols.http.auto", "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan.on", "uvicorn.lifespan.off",
    # 预览渲染走 WPS/Office COM（pywin32），都是延迟导入，显式补上
    "win32com", "win32com.client", "pythoncom", "pywintypes",
    "win32api", "win32timezone",
    # 托盘
    "pystray", "PIL",
]

# 第三方大件连同其数据文件整体收集（pptx 自带默认模板 XML，必须收）
for pkg in ("uvicorn", "openai", "pptx"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    [os.path.join(BACKEND, "app_launcher.py")],
    pathex=[BACKEND],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ppt-app",
    debug=False,
    strip=False,
    upx=False,
    console=False,                      # 无黑窗，靠托盘关闭
    icon=os.path.join(SPECPATH, "app.ico"),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="ppt-app",                     # → dist/ppt-app/
)
