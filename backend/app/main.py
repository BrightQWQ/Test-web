import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.core.config import settings
from app.core.database import engine, Base
from app.core.socket import sio
from app.routers import auth, templates, tasks, submissions, upload, ai, stats, users, lyria, zones, gemini
from app.utils.seed import seed_users


async def init_db():
    """初始化数据库：创建所有未存在的表。"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# FastAPI 应用实例
app = FastAPI(
    title="Shawfee API",
    version="1.0.0",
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


@app.on_event("startup")
async def on_startup():
    """应用启动时执行：创建数据库表 + 插入默认用户种子数据。"""
    await init_db()
    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        await seed_users(db)


# Socket.io 连接事件
@sio.event
async def connect(sid, environ, auth):
    """客户端连接时触发。"""
    print(f"Client connected: {sid}")


@sio.event
async def disconnect(sid):
    """客户端断开时触发。"""
    print(f"Client disconnected: {sid}")


# 将 FastAPI 包装为 Socket.io ASGI 应用（使 Socket.io 和 FastAPI 共用同一个服务）
app = socketio.ASGIApp(sio, other_asgi_app=app)
