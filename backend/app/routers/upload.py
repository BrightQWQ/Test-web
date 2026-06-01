import asyncio
import os
import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.schemas import UploadResponse
from app.services.submission_service import get_media_type_dir

router = APIRouter()

# 允许上传的文件类型（MIME）
ALLOWED_AUDIO = {"audio/wav", "audio/mpeg", "audio/flac", "audio/ogg", "audio/aac", "audio/mp3"}
ALLOWED_VIDEO = {"video/mp4", "video/quicktime", "video/webm", "video/avi", "video/x-msvideo"}
ALLOWED_IMAGE = {"image/jpeg", "image/png", "image/gif", "image/webp", "image/bmp"}
ALLOWED_TYPES = ALLOWED_AUDIO | ALLOWED_VIDEO | ALLOWED_IMAGE


def get_file_ext(filename: str) -> str:
    """从文件名中提取扩展名（小写）。"""
    return os.path.splitext(filename)[1].lower()


def _write_file(path: str, data: bytes) -> None:
    """同步文件写入（用于在线程池中执行，避免阻塞异步事件循环）。"""
    with open(path, "wb") as f:
        f.write(data)


@router.post("", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """文件上传接口。

    校验文件类型（音频/视频/图片）和大小，按用户 ID 分文件夹保存，
    返回文件的访问 URL（通过 /uploads/ 静态文件路由访问）。
    """
    content_type = file.content_type or "application/octet-stream"

    # 类型白名单校验
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed: {content_type}",
        )

    # 文件大小校验（默认 100MB）
    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {settings.MAX_FILE_SIZE} bytes",
        )

    # 按媒体类型和用户 ID 分文件夹保存
    ext = get_file_ext(file.filename or "")
    unique_name = f"{uuid.uuid4().hex}{ext}"
    media_type = get_media_type_dir(content_type)
    user_dir = os.path.join(settings.UPLOAD_DIR, "uploads", media_type, str(current_user.id))
    os.makedirs(user_dir, exist_ok=True)
    file_path = os.path.join(user_dir, unique_name)

    await asyncio.to_thread(_write_file, file_path, content)

    return UploadResponse(
        url=f"/uploads/uploads/{media_type}/{current_user.id}/{unique_name}",
        filename=file.filename or unique_name,
        type=content_type,
    )
