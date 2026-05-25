import socketio
from app.core.config import settings

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=settings.cors_origin_list,
)


async def broadcast_event(event: str, data: dict):
    await sio.emit(event, data)
