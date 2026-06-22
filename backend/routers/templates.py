"""模板库：列模板、取每页字段 schema、每页缩略图。"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from core import catalog, render

router = APIRouter()


@router.get("/templates")
def get_templates():
    return {"templates": catalog.list_templates()}


@router.get("/templates/{template_id}")
def get_template(template_id: str):
    try:
        return catalog.get_catalog(template_id)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))


@router.post("/templates/{template_id}/rebuild")
def rebuild_template(template_id: str):
    try:
        cat = catalog.get_catalog(template_id, rebuild=True)
        render.template_thumbs(template_id, force=True)
        return cat
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))


@router.get("/templates/{template_id}/thumb/{page}")
def get_thumb(template_id: str, page: int):
    try:
        thumbs = render.template_thumbs(template_id)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        raise HTTPException(500, f"渲染失败（需本机装 WPS/PowerPoint）：{e}")
    png = thumbs / f"p{page}.png"
    if not png.is_file():
        raise HTTPException(404, "页码超出范围")
    return FileResponse(png)
