"""历史记录：列表 / 详情（载回编辑）/ 删除 / 单页重生。
预览、下载复用 generate 路由的 /generate/preview、/generate/download。
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from settings import OUTPUT_DIR
from core import catalog, ai_client, render, history
from core.pptx_fill import assemble_deck, generate_deck

router = APIRouter()


@router.get("/history")
def list_history():
    return {"records": history.list_records()}


@router.get("/history/{file}")
def get_history(file: str):
    rec = history.load_record(file)
    if not rec:
        raise HTTPException(404, "历史记录不存在或没有可编辑的存档")
    return rec


@router.delete("/history/{file}")
def delete_history(file: str):
    ok = history.delete_record(file)
    return {"deleted": ok, "file": file}


class RegenPageRequest(BaseModel):
    seq: int     # assembly 下标（从 0 开始）


@router.post("/history/{file}/regenerate-page")
def regenerate_page(file: str, req: RegenPageRequest):
    rec = history.load_record(file)
    if not rec:
        raise HTTPException(404, "无该成品的可编辑存档，无法单页重生")
    assembly = rec.get("assembly") or []
    if req.seq < 0 or req.seq >= len(assembly):
        raise HTTPException(400, "页码超出范围")

    template_id = rec["template_id"]
    out_path = OUTPUT_DIR / rec["file"]
    if not out_path.is_file():
        raise HTTPException(404, "成品文件已不存在")

    cat = catalog.get_catalog(template_id)
    by_idx = {p["index"]: p for p in cat["pages"]}
    item = assembly[req.seq]
    mode = rec.get("mode", "wizard")
    inputs = rec.get("inputs") or {}

    # 该页对应的模板原始页号：wizard 用 src，expert 用 index
    src = int(item.get("src", item.get("index")))
    page = by_idx.get(src)
    if not page:
        raise HTTPException(400, "该页在模板中已不存在")

    try:
        if mode == "expert":
            vals_map = ai_client.fill_fields(
                inputs.get("topic", "") or rec.get("template_id", ""),
                [{"index": src, "desc": page.get("desc", ""), "fields": page.get("fields", [])}],
                inputs.get("instructions", ""),
            )
            new_vals = vals_map.get(src, {})
        else:
            outline = inputs.get("outline") or []
            oi = outline[req.seq] if req.seq < len(outline) else {}
            slide_spec = {
                "seq": 1, "src": src,
                "title": oi.get("title", ""), "brief": oi.get("brief", ""),
                "fields": page["fields"],
                "block_type": page.get("block_type", ""),
                "groups": page.get("groups", []),
            }
            written = ai_client.write_deck(
                inputs.get("article", ""), [slide_spec],
                answers=inputs.get("answers", []),
                constraints=inputs.get("constraints", ""),
            )
            new_vals = (written[0].get("values") if written else {}) or {}
    except Exception as e:
        raise HTTPException(502, f"AI 重写本页失败：{e}")

    if not new_vals:
        raise HTTPException(502, "AI 没有产出本页内容，请重试")

    # patch 这一页的 values（键统一成字符串，便于 JSON 存档）
    item["values"] = {str(k): v for k, v in new_vals.items()}
    assembly[req.seq] = item

    # 用全量 assembly 重新组卷写回同一文件
    try:
        if mode == "expert":
            generate_deck(template_id,
                          [{"index": int(a.get("index", a.get("src"))), "values": a.get("values") or {}}
                           for a in assembly],
                          out_path=out_path)
        else:
            assemble_deck(template_id,
                          [{"src": int(a.get("src", a.get("index"))), "values": a.get("values") or {}}
                           for a in assembly],
                          out_path=out_path)
    except Exception as e:
        raise HTTPException(500, f"重新组卷失败：{e}")

    history.update_record(rec)

    # 重渲染预览（失败不阻断）
    preview_ok = True
    try:
        render.deck_preview(out_path)
    except Exception:
        preview_ok = False

    return {"ok": True, "page_no": req.seq + 1, "values": item["values"],
            "preview_ok": preview_ok}
