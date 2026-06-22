"""历史记录：每次生成落一份 manifest（全部输入 + 最终每页内容），
供前端历史列表、载回继续编辑、单页重生复用。

manifest 存 HISTORY_DIR/<stem>.json，stem = 成品 pptx 的文件名去扩展名。
预览/下载复用 generate 路由现有的 CACHE_DIR / OUTPUT_DIR，不在这里重复。
"""
import json
import time
from pathlib import Path

from settings import OUTPUT_DIR, CACHE_DIR, HISTORY_DIR

MANIFEST_VERSION = 1


def _manifest_path(stem: str) -> Path:
    return HISTORY_DIR / f"{stem}.json"


def _safe_stem(file: str) -> str:
    """把外部传入的 file 归一成纯文件名的 stem，挡路径穿越。"""
    name = Path(file).name            # 去掉任何目录部分
    return Path(name).stem


def _template_name(template_id: str) -> str:
    try:
        from core.catalog import get_catalog
        return get_catalog(template_id).get("name", template_id)
    except Exception:
        return template_id


def save_record(file_stem: str, *, mode: str, template_id: str,
                pages: int, inputs: dict, assembly: list[dict]) -> Path:
    """落一条 manifest。失败由调用方决定是否忽略（不应阻断导出）。"""
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    rec = {
        "v": MANIFEST_VERSION,
        "file": f"{file_stem}.pptx",
        "mode": mode,                 # "wizard" | "expert"
        "template_id": template_id,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "ts": int(time.time()),
        "pages": pages,
        "inputs": inputs or {},
        "assembly": assembly or [],
    }
    path = _manifest_path(file_stem)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    return path


def _derive_title(rec: dict) -> str:
    inp = rec.get("inputs") or {}
    outline = inp.get("outline") or []
    if outline:
        t = (outline[0].get("title") or "").strip()
        if t:
            return t[:40]
    art = (inp.get("article") or "").strip()
    if art:
        return art.splitlines()[0][:40]
    topic = (inp.get("topic") or "").strip()
    if topic:
        return topic[:40]
    return rec.get("template_id", "未命名")


def _summary(rec: dict) -> dict:
    stem = Path(rec["file"]).stem
    return {
        "file": rec["file"],
        "mode": rec.get("mode", ""),
        "template_id": rec.get("template_id", ""),
        "template_name": _template_name(rec.get("template_id", "")),
        "title": _derive_title(rec),
        "created_at": rec.get("created_at", ""),
        "ts": rec.get("ts", 0),
        "pages": rec.get("pages", len(rec.get("assembly") or [])),
        "preview_ready": (CACHE_DIR / stem).is_dir(),
        "legacy": False,
    }


def list_records() -> list[dict]:
    """全部历史摘要，按时间倒序。没有 manifest 的旧 pptx 也兜底列出。"""
    out: list[dict] = []
    seen: set[str] = set()

    if HISTORY_DIR.is_dir():
        for mf in HISTORY_DIR.glob("*.json"):
            try:
                with open(mf, "r", encoding="utf-8") as f:
                    rec = json.load(f)
            except Exception:
                continue
            # manifest 对应的 pptx 已被删 → 跳过这条孤儿 manifest
            if not (OUTPUT_DIR / rec.get("file", "")).is_file():
                continue
            s = _summary(rec)
            out.append(s)
            seen.add(s["file"])

    # 兜底：output 里有、但没 manifest 的旧成品
    if OUTPUT_DIR.is_dir():
        for p in OUTPUT_DIR.glob("*.pptx"):
            if p.name in seen:
                continue
            tpl = p.stem.rsplit("_", 2)[0] if "_" in p.stem else p.stem
            st = p.stat()
            out.append({
                "file": p.name,
                "mode": "",
                "template_id": tpl,
                "template_name": _template_name(tpl),
                "title": tpl,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
                "ts": int(st.st_mtime),
                "pages": 0,
                "preview_ready": (CACHE_DIR / p.stem).is_dir(),
                "legacy": True,
            })

    out.sort(key=lambda r: r.get("ts", 0), reverse=True)
    return out


def load_record(file: str) -> dict | None:
    """完整 manifest（含 inputs/assembly），供载回编辑/单页重生。"""
    stem = _safe_stem(file)
    path = _manifest_path(stem)
    if not path.is_file():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def update_record(rec: dict) -> None:
    """回写整条 manifest（单页重生后更新 assembly 用）。"""
    stem = Path(rec["file"]).stem
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    with open(_manifest_path(stem), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)


def delete_record(file: str) -> bool:
    """删成品 pptx + 预览缓存目录 + manifest。返回是否删到了 pptx。"""
    stem = _safe_stem(file)
    name = f"{stem}.pptx"
    pptx = OUTPUT_DIR / name
    # 只允许删 OUTPUT_DIR 内的文件
    deleted = False
    try:
        if pptx.is_file() and OUTPUT_DIR.resolve() in pptx.resolve().parents:
            pptx.unlink()
            deleted = True
    except Exception:
        pass
    # 预览缓存目录
    cache_dir = CACHE_DIR / stem
    if cache_dir.is_dir():
        for f in cache_dir.glob("*"):
            try:
                f.unlink()
            except Exception:
                pass
        try:
            cache_dir.rmdir()
        except Exception:
            pass
    # manifest
    mf = _manifest_path(stem)
    if mf.is_file():
        try:
            mf.unlink()
        except Exception:
            pass
    return deleted
