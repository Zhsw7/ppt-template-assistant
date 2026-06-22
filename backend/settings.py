"""
后端唯一配置入口。
所有模块从这里导入路径常量和运行时参数，不直接读取 .env 或硬编码值。
（结构镜像 mo/novel，端口/默认值改为 PPT 工具专用。）
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent

# ── 冻结（PyInstaller 打包）感知 ──────────────────────
FROZEN: bool = bool(getattr(sys, "frozen", False))
# 资源根：随包只读资源（data-seed / 前端 dist）的所在；冻结时为 _MEIPASS
BUNDLE_DIR: Path = Path(getattr(sys, "_MEIPASS", BASE_DIR))

# ── 数据目录（DATA_HOME 与代码分离）────────────────────
#   冻结：exe 同级 data-external（便携、可写、换机器整目录搬）
#   开发：<project_root>/data-external/
#   PPT_DATA_HOME 环境变量可覆盖
_data_home_env = os.getenv("PPT_DATA_HOME", "").strip()
if _data_home_env:
    DATA_HOME: Path = Path(_data_home_env).resolve()
elif FROZEN:
    DATA_HOME = (Path(sys.executable).parent / "data-external").resolve()
else:
    DATA_HOME = (BASE_DIR.parent / "data-external").resolve()

DATA_DIR: Path = DATA_HOME
TEMPLATES_DIR: Path = DATA_DIR / "templates"   # 模板库（seed 首启复制进来，可后续增删）
OUTPUT_DIR: Path = DATA_DIR / "output"         # 生成的成品 pptx
CACHE_DIR: Path = DATA_DIR / "cache"           # 渲染缩略图/预览缓存
HISTORY_DIR: Path = DATA_DIR / "history"       # 每次生成的 manifest（文章/大纲/答复/最终内容），供历史载回编辑+单页重生
SETTINGS_YAML: Path = DATA_DIR / "config" / "settings.yaml"

# ── .env 加载（优先 DATA_HOME/.env，回退 backend/.env）──
_env_at_data = DATA_HOME / ".env"
_env_at_backend = BASE_DIR / ".env"
if _env_at_data.exists():
    load_dotenv(_env_at_data)
elif _env_at_backend.exists():
    load_dotenv(_env_at_backend)

# ── 服务 ──────────────────────────────────────────────
HOST: str = os.getenv("HOST", "127.0.0.1")
PORT: int = int(os.getenv("PORT", "2002"))
API_PREFIX: str = "/api"
ALLOWED_ORIGINS: list[str] = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:3722,http://127.0.0.1:3722",
).split(",")

# ── AI 提供商默认值（fallback，优先读 settings.yaml）────
DEFAULT_PROVIDER: str = os.getenv("ACTIVE_PROVIDER", "deepseek")
DEFAULT_MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "8192"))
DEFAULT_TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))

# provider → {base_url, default_model}
# DeepSeek 已升级 V4：deepseek-v4-flash(便宜/高吞吐) / deepseek-v4-pro(质量优先)。
# 旧名 deepseek-chat / deepseek-reasoner 将于 2026/07/24 废弃。
PROVIDER_DEFAULTS: dict[str, dict] = {
    "deepseek": {"base_url": "https://api.deepseek.com", "model": "deepseek-v4-flash"},
    "openai":   {"base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini"},
}

# ── API Key 查找表（provider → 环境变量名）────────────
PROVIDER_KEY_ENV: dict[str, str] = {
    "deepseek": "DEEPSEEK_API_KEY",
    "openai":   "OPENAI_API_KEY",
}

SUPPORTED_PROVIDERS: frozenset[str] = frozenset(PROVIDER_DEFAULTS.keys())
