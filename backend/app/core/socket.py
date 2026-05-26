import socketio
from app.core.config import settings

# Socket.io 异步服务器实例（ASGI 模式）
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=settings.cors_origin_list,
)


async def broadcast_event(event: str, data: dict):
    """向所有已连接的 Socket.io 客户端广播事件。

    用于任务发布、新提交等实时通知场景。
    """
    await sio.emit(event, data)
