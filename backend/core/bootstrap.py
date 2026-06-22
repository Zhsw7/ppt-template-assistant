"""启动期数据目录初始化：DATA_HOME 不存在/无模板 → 从 data-seed 复制模板库。"""
import shutil
import sys
from pathlib import Path

from settings import (BASE_DIR, BUNDLE_DIR, DATA_HOME, TEMPLATES_DIR,
                      OUTPUT_DIR, CACHE_DIR, SETTINGS_YAML, FROZEN)

# 冻结时 data-seed 随包进 _MEIPASS（只读）；开发时在 backend/data-seed
SEED_DIR = (BUNDLE_DIR if FROZEN else BASE_DIR) / "data-seed"


def _dir_has_content(path: Path) -> bool:
    if not path.exists() or not path.is_dir():
        return False
    for child in path.iterdir():
        if child.name == ".gitkeep":
            continue
        return True
    return False


def ensure_data_home() -> None:
    """首启把 data-seed/templates 复制到 DATA_HOME/templates；已有内容则不动。"""
    try:
        DATA_HOME.mkdir(parents=True, exist_ok=True)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"[ERROR] 无法创建 DATA_HOME={DATA_HOME}: {exc}", file=sys.stderr)
        raise

    # 种子配置（含 API Key/模型）：首启复制到 DATA_HOME/config，已存在则不覆盖
    seed_config = SEED_DIR / "config" / "settings.yaml"
    if seed_config.exists() and not SETTINGS_YAML.exists():
        try:
            SETTINGS_YAML.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(seed_config, SETTINGS_YAML)
            print(f"[INFO] 首次启动：初始化配置 → {SETTINGS_YAML}", file=sys.stderr)
        except OSError as exc:
            print(f"[WARN] 配置初始化失败：{exc}", file=sys.stderr)

    # 逐个模板补种：缺哪个补哪个；已存在的绝不覆盖（保护用户改过的 catalog/semantics）。
    # 这样升级新版本时，包里新增的模板也能进到老用户的模板库里。
    seed_templates = SEED_DIR / "templates"
    if not seed_templates.exists():
        print(f"[WARN] seed 模板目录不存在（{seed_templates}），模板库为空。", file=sys.stderr)
        TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
        return

    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    added = 0
    for tdir in sorted(seed_templates.iterdir()):
        if not tdir.is_dir():
            continue
        dest = TEMPLATES_DIR / tdir.name
        if dest.exists():
            continue  # 已有同名模板 → 跳过，不覆盖用户改动
        shutil.copytree(tdir, dest)
        added += 1
        print(f"[INFO] 补种模板：{tdir.name} → {dest}", file=sys.stderr)
    if added:
        print(f"[INFO] 模板库补种完成，新增 {added} 个。", file=sys.stderr)
