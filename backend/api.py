from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from settings import API_PREFIX, ALLOWED_ORIGINS, BASE_DIR, BUNDLE_DIR, FROZEN
from core.bootstrap import ensure_data_home

# 启动时初始化数据目录：首启把 seed 模板库复制到 DATA_HOME
ensure_data_home()

from core.config import get_active_provider
from routers import templates, generate, config as config_router, history

app = FastAPI(title="PPT 模板助手 API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(templates.router, prefix=API_PREFIX)
app.include_router(generate.router, prefix=API_PREFIX)
app.include_router(config_router.router, prefix=API_PREFIX)
app.include_router(history.router, prefix=API_PREFIX)


@app.get(f"{API_PREFIX}/status")
def status():
    return {"server_status": "running", "active_provider": get_active_provider()}


# ── 同源伺服前端（打包后由后端直接发 Vue dist；dev 下若无 dist 则跳过）──
_DIST_DIR = (BUNDLE_DIR / "frontend_dist") if FROZEN else (BASE_DIR.parent / "frontend" / "dist")

if _DIST_DIR.is_dir():
    _INDEX_HTML = _DIST_DIR / "index.html"
    _DIST_ROOT = _DIST_DIR.resolve()

    @app.get("/")
    def _spa_index():
        return FileResponse(_INDEX_HTML)

    @app.get("/{full_path:path}")
    def _spa_fallback(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (_DIST_DIR / full_path).resolve()
        if candidate.is_file() and _DIST_ROOT in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(_INDEX_HTML)
