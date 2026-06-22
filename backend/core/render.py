"""把 pptx 渲染成每页 PNG，供模板缩略图 + 成品预览。

依赖本机装了 WPS(Kwpp.Application) 或 PowerPoint(PowerPoint.Application)。
COM 是单线程套间：用全局锁串行执行，每次调用自管 CoInitialize/CoUninitialize。
"""
import sys
import threading
from pathlib import Path

from settings import TEMPLATES_DIR, CACHE_DIR

_LOCK = threading.Lock()
_ENGINES = ("Kwpp.Application", "PowerPoint.Application")

# 16:9 导出像素
_EXPORT_W = 1280
_EXPORT_H = 720


class RenderError(RuntimeError):
    pass


def available() -> bool:
    """探测是否有可用 COM 渲染引擎。"""
    try:
        import win32com.client as w  # noqa
        import pythoncom
    except Exception:
        return False
    pythoncom.CoInitialize()
    try:
        for prog in _ENGINES:
            try:
                app = w.Dispatch(prog)
                try:
                    app.Quit()
                except Exception:
                    pass
                return True
            except Exception:
                continue
        return False
    finally:
        pythoncom.CoUninitialize()


def _render(pptx_path: Path, out_dir: Path, only_indices: list[int] | None = None) -> list[Path]:
    import win32com.client as w
    import pythoncom

    out_dir.mkdir(parents=True, exist_ok=True)
    pythoncom.CoInitialize()
    app = None
    pres = None
    last_err = None
    try:
        for prog in _ENGINES:
            try:
                app = w.Dispatch(prog)
                break
            except Exception as e:
                last_err = e
                app = None
        if app is None:
            raise RenderError(f"未找到 WPS/PowerPoint COM 引擎: {last_err}")
        try:
            app.Visible = False  # WPS 这里会抛，忽略
        except Exception:
            pass

        pres = app.Presentations.Open(str(pptx_path), WithWindow=False)
        total = pres.Slides.Count
        targets = only_indices or range(1, total + 1)
        outs = []
        for i in targets:
            if i < 1 or i > total:
                continue
            png = out_dir / f"p{i}.png"
            pres.Slides(i).Export(str(png), "PNG", _EXPORT_W, _EXPORT_H)
            outs.append(png)
        return outs
    finally:
        try:
            if pres is not None:
                pres.Close()
        except Exception:
            pass
        try:
            if app is not None:
                app.Quit()
        except Exception:
            pass
        pythoncom.CoUninitialize()


def render_pptx(pptx_path: Path, out_dir: Path, only_indices: list[int] | None = None) -> list[Path]:
    with _LOCK:
        return _render(Path(pptx_path), Path(out_dir), only_indices)


def _find_pptx(tpl_dir: Path) -> Path | None:
    for p in sorted(tpl_dir.glob("*.pptx")):
        if not p.name.startswith("~$"):
            return p
    return None


def template_thumbs(template_id: str, force: bool = False) -> Path:
    """渲染（或复用缓存）模板每页缩略图，返回 thumbs 目录。"""
    tpl_dir = TEMPLATES_DIR / template_id
    pptx = _find_pptx(tpl_dir)
    if not pptx:
        raise FileNotFoundError(f"模板无 pptx: {template_id}")
    thumbs = tpl_dir / "thumbs"
    # 缓存有效：thumbs 存在且比 pptx 新
    if thumbs.is_dir() and not force:
        pngs = list(thumbs.glob("p*.png"))
        if pngs and min(p.stat().st_mtime for p in pngs) >= pptx.stat().st_mtime:
            return thumbs
    render_pptx(pptx, thumbs)
    return thumbs


def deck_preview(pptx_path: Path) -> Path:
    """渲染成品 pptx 的每页预览到 CACHE_DIR/<stem>/，返回该目录。"""
    out = CACHE_DIR / Path(pptx_path).stem
    render_pptx(pptx_path, out)
    return out
