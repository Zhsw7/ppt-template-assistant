"""打包后的启动入口：起 uvicorn(127.0.0.1) 于守护线程 → 开浏览器 → 托盘常驻。

dev 仍用 main.py（reload=True）；本文件只服务于 PyInstaller 冻结产物，
也可直接 `python app_launcher.py` 本地自测同源伺服。
"""
import os
import sys
import time
import socket
import threading
import webbrowser
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 冻结 + console=False 时 stdout/stderr 为 None，写日志会崩；重定向到 exe 同级日志文件
if getattr(sys, "frozen", False) and (sys.stdout is None or sys.stderr is None):
    try:
        _logf = open(Path(sys.executable).parent / "ppt-launch.log", "a", encoding="utf-8")
        sys.stdout = sys.stderr = _logf
    except Exception:
        _null = open(os.devnull, "w")
        sys.stdout = sys.stderr = _null

import uvicorn

HOST = "127.0.0.1"
PREFERRED_PORT = 2002


def _pick_port(preferred: int = PREFERRED_PORT) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex((HOST, preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def _load_tray_image():
    from PIL import Image
    try:
        from settings import BUNDLE_DIR
        ico = BUNDLE_DIR / "app.ico"
        if ico.is_file():
            return Image.open(ico)
    except Exception:
        pass
    return Image.new("RGB", (64, 64), (255, 140, 0))


def _run_tray(server, url: str) -> None:
    import pystray

    def _open(icon, item):
        webbrowser.open(url)

    def _quit(icon, item):
        server.should_exit = True
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("打开界面", _open, default=True),
        pystray.MenuItem("退出", _quit),
    )
    tray = pystray.Icon("ppt", _load_tray_image(), "PPT 模板助手", menu)
    tray.run()
    server.should_exit = True
    os._exit(0)


def main() -> None:
    port = _pick_port()
    url = f"http://{HOST}:{port}/"

    from api import app  # 触发 bootstrap：首启 seed 出模板库

    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()

    for _ in range(100):
        if getattr(server, "started", False):
            break
        time.sleep(0.1)
    webbrowser.open(url)

    _run_tray(server, url)


if __name__ == "__main__":
    main()
