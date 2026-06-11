import logging
import socketio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import os

from app.core.config import settings
from app.core.database import engine, Base
from app.core.logging import setup_logging
from app.core.socket import sio
from app.routers import auth, templates, tasks, submissions, upload, ai, stats, users, lyria, zones, gemini, logs
from app.services.ai_queue import start_all_workers, stop_all_workers
from app.utils.seed import seed_users


async def init_db():
    """初始化数据库：创建所有未存在的表。"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan：管理应用生命周期事件。

    startup: 创建数据库表、插入种子数据、启动 AI Worker。
    shutdown: 优雅停止 AI Worker。
    """
    # ── Startup ───────────────────────────────────────────────
    setup_logging()
    logger = logging.getLogger("lifespan")

    try:
        await init_db()
        from app.core.database import AsyncSessionLocal
        async with AsyncSessionLocal() as db:
            await seed_users(db)

        # 启动所有 AI 生成 Worker（Gemini, Qwen, Lyria）
        await start_all_workers()
        logger.info("AI workers started")
    except Exception:
        logger.exception("启动阶段发生异常")
        raise

    yield  # 应用运行期间

    # ── Shutdown ──────────────────────────────────────────────
    logger.info("Shutting down AI workers...")
    try:
        await stop_all_workers(timeout=30.0)
        logger.info("AI workers stopped")
    except Exception:
        logger.exception("关闭阶段发生异常")
    finally:
        logging.shutdown()


# FastAPI 应用实例
app = FastAPI(
    title="Shawfee API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 跨域中间件（允许前端 dev server 访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 确保上传目录存在，并挂载为静态文件服务
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# 注册各模块路由
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(templates.router, prefix="/api/templates", tags=["templates"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["tasks"])
app.include_router(submissions.router, prefix="/api/submissions", tags=["submissions"])
app.include_router(upload.router, prefix="/api/upload", tags=["upload"])
app.include_router(ai.router, prefix="/api/ai", tags=["ai"])
app.include_router(stats.router, prefix="/api/stats", tags=["stats"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(lyria.router, prefix="/api/lyria", tags=["lyria"])
app.include_router(zones.router, prefix="/api/zones", tags=["zones"])
app.include_router(gemini.router, prefix="/api/gemini", tags=["gemini"])
app.include_router(logs.router, prefix="/api/logs", tags=["logs"])


# ── 全局异常捕获 ─────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """捕获所有未处理异常并记录。"""
    logger = logging.getLogger("exception")
    logger.exception(f"未处理异常: {request.method} {request.url.path}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# Socket.io 连接事件
@sio.event
async def connect(sid, environ, auth):
    """客户端连接时触发。"""
    logging.getLogger("socketio").info(f"Client connected: {sid}")


@sio.event
async def disconnect(sid):
    """客户端断开时触发。"""
    logging.getLogger("socketio").info(f"Client disconnected: {sid}")


# 将 FastAPI 包装为 Socket.io ASGI 应用（使 Socket.io 和 FastAPI 共用同一个服务）
app = socketio.ASGIApp(sio, other_asgi_app=app)
