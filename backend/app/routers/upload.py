import asyncio
import os
import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.schemas import UploadResponse

router = APIRouter()

ALLOWED_AUDIO = {"audio/wav", "audio/mpeg", "audio/flac", "audio/ogg", "audio/aac", "audio/mp3"}
ALLOWED_VIDEO = {"video/mp4", "video/quicktime", "video/webm", "video/avi", "video/x-msvideo"}
ALLOWED_TYPES = ALLOWED_AUDIO | ALLOWED_VIDEO


def get_file_ext(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def _write_file(path: str, data: bytes) -> None:
    with open(path, "wb") as f:
        f.write(data)


@router.post("", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    content_type = file.content_type or "application/octet-stream"

    if content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed: {content_type}",
        )

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {settings.MAX_FILE_SIZE} bytes",
        )

    ext = get_file_ext(file.filename or "")
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_name)

    await asyncio.to_thread(_write_file, file_path, content)

    return UploadResponse(
        url=f"/uploads/{unique_name}",
        filename=file.filename or unique_name,
        type=content_type,
    )
