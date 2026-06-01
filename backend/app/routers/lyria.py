import os
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from typing import Any, Dict

from app.core.config import settings
from app.dependencies.auth import get_current_user
from app.lyria3 import generate_music
from app.services.ai_service import (
    ensure_configured,
    create_job,
    process_ai_generation,
    get_job,
)

router = APIRouter()


def call_lyria(
    prompt: str,
    song_name: str,
    model: str,
    output_format: str,
) -> dict:
    """同步调用 Lyria（包装 generate_music，返回统一格式）。"""
    result = generate_music(
        prompt=prompt,
        api_key=settings.LYRIA_API_KEY,
        output_dir=settings.UPLOAD_DIR,
        name=song_name or None,
    )

    audio_url = None
    if result.get("audio_path"):
        rel_path = os.path.relpath(result["audio_path"], settings.UPLOAD_DIR)
        audio_url = f"/uploads/{rel_path.replace(os.sep, '/')}"

    return {
        "audio_url": audio_url,
        "text": result.get("text", ""),
        "output_folder": result.get("output_folder", ""),
    }


@router.post("/generate")
async def generate_lyria_music(
    payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
):
    """启动 Lyria 音乐生成任务。

    接收歌名、模型、输出格式和提示词，创建异步任务后返回 job_id。
    前端需通过 /status/{job_id} 轮询获取结果。
    """
    ensure_configured("lyria")

    song_name = payload.get("song_name", "")
    model = payload.get("model", "lyria-3-pro")
    output_format = payload.get("output_format", "MP3")
    prompt = payload.get("prompt", "")

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="prompt is required",
        )

    full_prompt = f"Generate a {output_format} song using model {model}. {prompt}"
    if song_name:
        full_prompt = f"Song name: {song_name}. " + full_prompt

    job_id = create_job(
        "lyria",
        getattr(current_user, "id", None),
        song_name=song_name,
        model=model,
        output_format=output_format,
        prompt=prompt,
    )

    background_tasks.add_task(
        process_ai_generation,
        job_id,
        "lyria",
        call_lyria,
        full_prompt,
        song_name,
        model,
        output_format,
    )

    return {
        "status": "pending",
        "job_id": job_id,
        "message": "Lyria generation job started",
    }


@router.get("/status/{job_id}")
async def get_generation_status(
    job_id: str,
    current_user=Depends(get_current_user),
):
    """查询 Lyria 音乐生成任务的状态和结果。"""
    job = get_job(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    return {
        "job_id": job["job_id"],
        "status": job["status"],
        "progress": job["progress"],
        "result": job.get("result"),
        "error": job.get("error"),
    }
