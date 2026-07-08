from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
import os
from pathlib import Path

from app.core.config import settings
from app.api.v1.health import router as health_router
from app.api.v1.sketch import router as sketch_router
from app.api.v1.user import router as user_router
from app.api.v1.admin import router as admin_router
from app.lifespan import lifespan


class NoCacheOutputsMiddleware(BaseHTTPMiddleware):
    """中间件：对 /static/outputs/ 下的文件禁用浏览器缓存"""

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        # 对编译产物（outputs 目录）禁止缓存，确保重新编译后浏览器能拿到最新图片
        if request.url.path.startswith(("/static/output/", "/static/outputs/")):
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response


def _ensure_static_dirs() -> Path:
    """Ensure upload/output/static directories exist and return the static root path."""
    upload_dir = Path(settings.UPLOAD_DIR)
    output_dir = Path(settings.OUTPUT_DIR)
    # Determine a common static root (usually app/static)
    try:
        common = Path(os.path.commonpath([str(upload_dir), str(output_dir)]))
    except Exception:
        common = Path("app/static")

    common.mkdir(parents=True, exist_ok=True)
    upload_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    return common


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url="/openapi.json",
    docs_url="/docs" if settings.DEBUG else "/docs",
    redoc_url=None,
    lifespan=lifespan,
)

# CORS（前端本地开发时可按需放宽）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 对 outputs 目录禁用缓存的中间件
app.add_middleware(NoCacheOutputsMiddleware)

# 路由注册
app.include_router(health_router, prefix="/api/v1")
app.include_router(sketch_router, prefix="/api/v1")
app.include_router(user_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")

# 静态文件挂载
_static_root = _ensure_static_dirs()
app.mount("/static", StaticFiles(directory=str(_static_root)), name="static")

@app.get("/")
def root():
    return {"message": "TikZ Generator backend ready", "docs": "/docs"}