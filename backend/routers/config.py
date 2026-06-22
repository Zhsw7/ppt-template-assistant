"""AI 提供商配置：列出/选择 provider，设置 api_key/model 等。"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from settings import SUPPORTED_PROVIDERS, PROVIDER_DEFAULTS
from core.config import (
    get_active_provider, set_active_provider, get_provider_config,
    update_provider_config, resolve_api_key,
)
from core import render

router = APIRouter()


class ProviderConfigRequest(BaseModel):
    api_key: str | None = None
    model: str | None = None
    base_url: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None


class SelectProviderRequest(BaseModel):
    provider: str


def _view(provider: str) -> dict:
    cfg = get_provider_config(provider)
    return {
        "provider": provider,
        "model": cfg.get("model", ""),
        "base_url": cfg.get("base_url", ""),
        "temperature": cfg.get("temperature"),
        "max_tokens": cfg.get("max_tokens"),
        "has_key": bool(resolve_api_key(provider)),
    }


@router.get("/config")
def get_config():
    active = get_active_provider()
    return {
        "active_provider": active,
        "supported": sorted(SUPPORTED_PROVIDERS),
        "providers": {p: _view(p) for p in sorted(SUPPORTED_PROVIDERS)},
        "render_available": render.available(),
    }


@router.post("/providers/select")
def select_provider(req: SelectProviderRequest):
    if req.provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(400, f"不支持的 provider: {req.provider}")
    set_active_provider(req.provider)
    return {"success": True, "active_provider": req.provider}


@router.put("/providers/{name}/config")
def update_provider(name: str, req: ProviderConfigRequest):
    if name not in SUPPORTED_PROVIDERS:
        raise HTTPException(400, f"不支持的 provider: {name}")
    updates = {}
    for field in ("api_key", "model", "base_url"):
        val = getattr(req, field)
        if val is not None:
            updates[field] = val.strip()
    if req.temperature is not None:
        updates["temperature"] = req.temperature
    if req.max_tokens is not None:
        updates["max_tokens"] = req.max_tokens
    if updates:
        update_provider_config(name, updates)
    return _view(name)
