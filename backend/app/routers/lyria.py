import asyncio
import os
import uuid
from typing import Any, Dict

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.core.config import settings
from app.dependencies.auth import get_current_user
from app.lyria3 import generate_music

router = APIRouter()

# In-memory job store（与 ai.py 一致，生产环境应替换为 Redis）
_jobs: Dict[str, Dict[str, Any]] = {}


def _ensure_configured():
    """检查 Lyria 配置是否已启用且 API Key 已设置。"""
    if not settings.LYRIA_ENABLE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Lyria generation is disabled. Set LYRIA_ENABLE=true to enable.",
        )
    if not settings.LYRIA_API_KEY or settings.LYRIA_API_KEY == "your-api-key-here":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LYRIA_API_KEY is not configured.",
        )


async def _process_generation(
    job_id: str,
    song_name: str,
    model: str,
    output_format: str,
    prompt: str,
) -> None:
    """后台任务：调用 Lyria 生成音乐并更新任务状态。"""
    try:
        _jobs[job_id]["status"] = "processing"
        _jobs[job_id]["progress"] = 30

        # 在线程池中执行阻塞的 Google API 调用
        result = await asyncio.to_thread(
            generate_music,
            prompt=prompt,
            api_key=settings.LYRIA_API_KEY,
            output_dir=settings.UPLOAD_DIR,
            name=song_name or None,
        )

        # 计算音频文件的相对 URL
        audio_url = None
        if result.get("audio_path"):
            rel_path = os.path.relpath(result["audio_path"], settings.UPLOAD_DIR)
            audio_url = f"/uploads/{rel_path.replace(os.sep, '/')}"

        _jobs[job_id]["status"] = "completed"
        _jobs[job_id]["progress"] = 100
        _jobs[job_id]["result"] = {
            "audio_url": audio_url,
            "text": result.get("text", ""),
            "output_folder": result.get("output_folder", ""),
        }
    except Exception as exc:
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["error"] = str(exc)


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
    _ensure_configured()

    song_name = payload.get("song_name", "")
    model = payload.get("model", "lyria-3-pro")
    output_format = payload.get("output_format", "MP3")
    prompt = payload.get("prompt", "")

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="prompt is required",
        )

    # 构建完整的生成提示词
    full_prompt = f"Generate a {output_format} song using model {model}. {prompt}"
    if song_name:
        full_prompt = f"Song name: {song_name}. " + full_prompt

    job_id = str(uuid.uuid4())
    _jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "progress": 0,
        "song_name": song_name,
        "model": model,
        "output_format": output_format,
        "prompt": prompt,
        "result": None,
        "error": None,
        "created_by": getattr(current_user, "id", None),
    }

    background_tasks.add_task(
        _process_generation, job_id, song_name, model, output_format, full_prompt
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
    job = _jobs.get(job_id)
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
