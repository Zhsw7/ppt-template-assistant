"""生成：AI 填字段 → 组卷导出 pptx → 预览 → 下载。"""
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from settings import OUTPUT_DIR, CACHE_DIR
from core import catalog, ai_client, render, history
from core.pptx_fill import generate_deck, assemble_deck

router = APIRouter()


# ── 向导式：文章 → 规划(大纲+反问) → 合成 ───────────────────────────
class PlanRequest(BaseModel):
    article: str
    target_pages: int | None = None
    constraints: str = ""


class OutlineItem(BaseModel):
    src: int
    title: str = ""
    brief: str = ""


class QA(BaseModel):
    q: str
    a: str = ""


class ComposeRequest(BaseModel):
    template_id: str
    article: str
    outline: list[OutlineItem]
    answers: list[QA] = []
    constraints: str = ""


@router.post("/plan")
def plan(req: PlanRequest):
    if not req.article.strip():
        raise HTTPException(400, "请输入文章内容")
    menu = catalog.templates_menu()
    if not menu:
        raise HTTPException(400, "模板库为空")
    try:
        result = ai_client.plan_deck(req.article, menu, req.target_pages, req.constraints)
    except Exception as e:
        raise HTTPException(502, f"AI 规划失败：{e}")
    # 校验/兜底模板
    ids = {t["id"] for t in menu}
    if result["template_id"] not in ids:
        result["template_id"] = menu[0]["id"]
    return result


@router.post("/compose")
def compose(req: ComposeRequest):
    if not req.outline:
        raise HTTPException(400, "大纲为空")
    cat = catalog.get_catalog(req.template_id)
    by_idx = {p["index"]: p for p in cat["pages"]}

    slides_spec = []
    for i, item in enumerate(req.outline, start=1):
        page = by_idx.get(item.src)
        if not page:
            continue
        slides_spec.append({
            "seq": i, "src": item.src, "title": item.title, "brief": item.brief,
            "fields": page["fields"],
            "block_type": page.get("block_type", ""),
            "groups": page.get("groups", []),
        })
    if not slides_spec:
        raise HTTPException(400, "大纲页号都不在模板范围内")

    try:
        written = ai_client.write_deck(
            req.article, slides_spec,
            answers=[{"q": qa.q, "a": qa.a} for qa in req.answers],
            constraints=req.constraints,
        )
    except Exception as e:
        raise HTTPException(502, f"AI 写内容失败：{e}")

    # write_deck 返回与 slides_spec 等长同序、页号权威 → 直接对齐
    assembly = [{"src": w["src"], "values": w.get("values") or {}} for w in written]
    filled = sum(1 for a in assembly if a["values"])
    if filled == 0:
        raise HTTPException(502, "AI 没有产出任何内容（详见 data-external/ai_debug.log），请重试或换模型/缩短文章")

    try:
        out = assemble_deck(req.template_id, assembly)
    except Exception as e:
        raise HTTPException(500, f"组卷导出失败：{e}")

    # 落历史 manifest（失败不阻断导出）
    try:
        history.save_record(
            out.stem, mode="wizard", template_id=req.template_id,
            pages=len(assembly),
            inputs={
                "article": req.article,
                "outline": [it.model_dump() for it in req.outline],
                "answers": [{"q": qa.q, "a": qa.a} for qa in req.answers],
                "constraints": req.constraints,
            },
            assembly=assembly,
        )
    except Exception:
        pass

    preview_ok, preview_err = True, ""
    try:
        render.deck_preview(out)
    except Exception as e:
        preview_ok, preview_err = False, str(e)
    return {"file": out.name, "pages": len(assembly),
            "preview_ok": preview_ok, "preview_err": preview_err}


class FillRequest(BaseModel):
    template_id: str
    topic: str
    pages: list[int]            # 选中的原始页号
    instructions: str = ""


class SelectionItem(BaseModel):
    index: int
    values: dict[str, str] = {}


class ExportRequest(BaseModel):
    template_id: str
    selections: list[SelectionItem]   # 按展示顺序


def _pages_schema(template_id: str, indices: list[int]) -> list[dict]:
    cat = catalog.get_catalog(template_id)
    by_idx = {p["index"]: p for p in cat["pages"]}
    out = []
    for i in indices:
        p = by_idx.get(i)
        if p:
            out.append({"index": i, "desc": p.get("desc", ""), "fields": p.get("fields", [])})
    return out


@router.post("/generate/fill")
def fill(req: FillRequest):
    """对选中页跑 AI，返回每页字段 + 生成的初稿值，供前端渲染可编辑表单。"""
    pages = _pages_schema(req.template_id, req.pages)
    if not pages:
        raise HTTPException(400, "未选择有效页面")
    try:
        values = ai_client.fill_fields(req.topic, pages, req.instructions)
    except Exception as e:
        raise HTTPException(502, f"AI 生成失败：{e}")
    result = []
    for p in pages:
        v = values.get(p["index"], {})
        result.append({
            "index": p["index"],
            "desc": p["desc"],
            "fields": p["fields"],
            "values": {str(f["id"]): v.get(f["id"], f.get("sample", "")) for f in p["fields"]},
        })
    return {"pages": result}


@router.post("/generate/export")
def export(req: ExportRequest):
    if not req.selections:
        raise HTTPException(400, "没有要导出的页面")
    selections = [{"index": s.index, "values": s.values} for s in req.selections]
    try:
        out = generate_deck(req.template_id, selections)
    except Exception as e:
        raise HTTPException(500, f"组卷导出失败：{e}")

    # 落历史 manifest（失败不阻断导出）
    try:
        history.save_record(
            out.stem, mode="expert", template_id=req.template_id,
            pages=len(selections), inputs={}, assembly=selections,
        )
    except Exception:
        pass

    # 渲染预览（失败不阻断下载）
    preview_ok, preview_err = True, ""
    try:
        render.deck_preview(out)
    except Exception as e:
        preview_ok, preview_err = False, str(e)
    return {
        "file": out.name,
        "pages": len(selections),
        "preview_ok": preview_ok,
        "preview_err": preview_err,
    }


@router.get("/generate/preview/{file}/{page}")
def preview(file: str, page: int):
    pptx = OUTPUT_DIR / file
    if not pptx.is_file():
        raise HTTPException(404, "成品不存在")
    png = CACHE_DIR / Path(file).stem / f"p{page}.png"
    if not png.is_file():
        try:
            render.deck_preview(pptx)
        except Exception as e:
            raise HTTPException(500, f"预览渲染失败：{e}")
    if not png.is_file():
        raise HTTPException(404, "页码超出范围")
    return FileResponse(png)


@router.get("/generate/download/{file}")
def download(file: str):
    pptx = OUTPUT_DIR / file
    if not pptx.is_file():
        raise HTTPException(404, "成品不存在")
    return FileResponse(
        pptx,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename=file,
    )
