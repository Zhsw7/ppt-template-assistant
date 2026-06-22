"""settings.yaml 读写 + provider/api_key 解析。镜像 novel/core/config.py，去掉小说相关。"""
import os
import yaml
from settings import (
    SETTINGS_YAML, DEFAULT_PROVIDER, PROVIDER_KEY_ENV, PROVIDER_DEFAULTS,
)

_settings_cache: dict | None = None


def _read_yaml(path) -> dict:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _write_yaml(path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True)


def load_settings() -> dict:
    global _settings_cache
    if _settings_cache is None:
        _settings_cache = _read_yaml(SETTINGS_YAML)
    return _settings_cache


def save_settings(settings: dict) -> None:
    global _settings_cache
    _write_yaml(SETTINGS_YAML, settings)
    _settings_cache = settings


def get_active_provider() -> str:
    return load_settings().get("active_provider", DEFAULT_PROVIDER)


def set_active_provider(provider: str) -> None:
    s = load_settings().copy()
    s["active_provider"] = provider
    save_settings(s)


def get_provider_config(provider: str | None = None) -> dict:
    """合并：内置默认(base_url/model) + 用户在 settings.yaml 里覆盖的值。"""
    s = load_settings()
    p = provider or s.get("active_provider", DEFAULT_PROVIDER)
    merged = dict(PROVIDER_DEFAULTS.get(p, {}))
    merged.update(s.get("providers", {}).get(p, {}))
    return merged


def get_all_providers() -> dict:
    return load_settings().get("providers", {})


def update_provider_config(provider: str, updates: dict) -> None:
    s = load_settings().copy()
    s.setdefault("providers", {}).setdefault(provider, {}).update(updates)
    save_settings(s)


def resolve_api_key(provider: str) -> str:
    """优先用 settings.yaml 里 UI 填的 key，为空再回退环境变量。"""
    stored = (get_provider_config(provider).get("api_key") or "").strip()
    if stored:
        return stored
    return os.getenv(PROVIDER_KEY_ENV.get(provider, ""), "")
