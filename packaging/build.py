"""一键打包：前端构建 → 生成图标 → PyInstaller → Inno Setup 安装包（落到 output/）。

用法（项目根或任意目录均可）：
    python packaging/build.py            # 全流程（exe + 安装包，内置 key）
    python packaging/build.py --no-key   # 不内置 key 的版本 → output/ppt-app-nokey-setup.exe
    python packaging/build.py --no-installer   # 只到 exe，跳过 Inno Setup

前置：
    pip install -r backend/requirements.txt      # 运行时依赖
    pip install -r requirements-build.txt        # 打包专用（pyinstaller/pystray/pillow）
    Inno Setup（出安装包需要）：winget install JRSoftware.InnoSetup
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Windows 控制台默认 cp1252，print 里的 ✓/✗ 等字符会 UnicodeEncodeError 崩脚本。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FRONTEND = ROOT / "frontend"
OUTPUT = ROOT / "output"

ISCC_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
    Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    Path.home() / "AppData" / "Local" / "Programs" / "Inno Setup 6" / "ISCC.exe",
]


def run(cmd, cwd=None, shell=False):
    print(f"\n[build] $ {cmd if isinstance(cmd, str) else ' '.join(map(str, cmd))}")
    subprocess.run(cmd, cwd=cwd, shell=shell, check=True)


def find_iscc():
    found = shutil.which("ISCC") or shutil.which("iscc")
    if found:
        return Path(found)
    for c in ISCC_CANDIDATES:
        if c.is_file():
            return c
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-installer", action="store_true", help="只构建 exe，跳过 Inno Setup")
    ap.add_argument("--no-key", action="store_true", help="不内置 API Key（首启让用户自己填）")
    args = ap.parse_args()

    if args.no_key:
        os.environ["PPT_NO_KEY"] = "1"   # 传给 ppt.spec：排除 data-seed/config
        print("[build] 模式：不内置 key（→ ppt-app-nokey-setup.exe）")

    # 1. 前端构建
    run("npm run build", cwd=FRONTEND, shell=True)

    # 2. 生成图标
    run([sys.executable, str(HERE / "make_icon.py")])

    # 3. PyInstaller（从项目根跑，产物在 dist/ppt-app/）
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(HERE / "ppt.spec")], cwd=ROOT)

    exe = ROOT / "dist" / "ppt-app" / "ppt-app.exe"
    if not exe.is_file():
        print(f"[build] ✗ 未找到 exe：{exe}", file=sys.stderr)
        sys.exit(1)
    print(f"[build] ✓ exe 就绪：{exe}")

    if args.no_installer:
        print("[build] 跳过安装包（--no-installer）。绿色版整目录：dist/ppt-app/")
        return

    # 4. Inno Setup → output/ppt-app-setup.exe
    OUTPUT.mkdir(parents=True, exist_ok=True)
    iscc = find_iscc()
    if not iscc:
        print(
            "\n[build] ⚠ 没找到 Inno Setup 的 ISCC.exe，已生成 exe 但未出安装包。\n"
            "        安装：winget install JRSoftware.InnoSetup\n"
            "        装好后单独跑：\n"
            f'        "{ISCC_CANDIDATES[0]}" "{HERE / "installer.iss"}"\n',
            file=sys.stderr,
        )
        sys.exit(2)

    iscc_cmd = [str(iscc)]
    if args.no_key:
        iscc_cmd.append("/DNOKEY")
    iscc_cmd.append(str(HERE / "installer.iss"))
    run(iscc_cmd, cwd=HERE)
    setup = OUTPUT / ("ppt-app-nokey-setup.exe" if args.no_key else "ppt-app-setup.exe")
    print(f"\n[build] ✓ 安装包就绪：{setup}" if setup.is_file() else "[build] 安装包已生成，见 output/")


if __name__ == "__main__":
    main()
