import asyncio
import base64
import os
import subprocess
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.core.config import settings
from app.dependencies.auth import get_current_user

router = APIRouter()

# In-memory job store
_jobs: Dict[str, Dict[str, Any]] = {}


def _get_ffmpeg_path() -> Optional[str]:
    """获取 FFmpeg 可执行文件路径。"""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        # 尝试系统 PATH 中的 ffmpeg
        for cmd in ["ffmpeg", "ffmpeg.exe"]:
            import shutil
            path = shutil.which(cmd)
            if path:
                return path
        return None


def _compress_video_for_gemini(input_path: str, output_path: str) -> bool:
    """用 FFmpeg 压缩视频，降低分辨率和帧率以减少 Gemini token。

    目标：480p 分辨率，2fps，单声道音频。
    """
    ffmpeg = _get_ffmpeg_path()
    if not ffmpeg:
        return False

    cmd = [
        ffmpeg,
        "-y",
        "-i", input_path,
        "-vf", "scale=-2:480,fps=2",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "28",
        "-c:a", "aac",
        "-b:a", "64k",
        "-ac", "1",
        "-movflags", "+faststart",
        output_path,
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        return result.returncode == 0 and os.path.exists(output_path)
    except Exception:
        return False


def _ensure_configured():
    """检查 Gemini AI 配置是否已启用且 API Key 已设置。"""
    if not settings.GEMINI_ENABLE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini AI is disabled. Set GEMINI_ENABLE=true to enable.",
        )
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "your-gemini-api-key-here":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GEMINI_API_KEY is not configured.",
        )


def _url_to_base64(url: str) -> Optional[str]:
    """将本地文件 URL 转为 base64 data URI。"""
    if url.startswith("http://") or url.startswith("https://"):
        from urllib.parse import urlparse
        path = urlparse(url).path
    else:
        path = url

    if path.startswith("/uploads/"):
        relative_path = path[len("/uploads/"):]
    elif path.startswith("uploads/"):
        relative_path = path[len("uploads/"):]
    else:
        return None

    file_path = os.path.join(settings.UPLOAD_DIR, relative_path)
    if not os.path.exists(file_path):
        return None

    try:
        with open(file_path, "rb") as f:
            data = f.read()
        mime = "application/octet-stream"
        if file_path.endswith((".jpg", ".jpeg")):
            mime = "image/jpeg"
        elif file_path.endswith(".png"):
            mime = "image/png"
        elif file_path.endswith(".gif"):
            mime = "image/gif"
        elif file_path.endswith(".webp"):
            mime = "image/webp"
        elif file_path.endswith(".mp4"):
            mime = "video/mp4"
        elif file_path.endswith(".webm"):
            mime = "video/webm"
        elif file_path.endswith((".wav", ".mp3", ".ogg", ".aac", ".flac")):
            mime = "audio/mpeg"

        b64 = base64.b64encode(data).decode("utf-8")
        return f"data:{mime};base64,{b64}"
    except Exception:
        return None


def _url_to_path(url: str) -> Optional[str]:
    """将 URL 转为本地文件路径。"""
    if url.startswith("http://") or url.startswith("https://"):
        from urllib.parse import urlparse
        path = urlparse(url).path
    else:
        path = url
    if path.startswith("/uploads/"):
        relative_path = path[len("/uploads/"):]
    elif path.startswith("uploads/"):
        relative_path = path[len("uploads/"):]
    else:
        return None
    file_path = os.path.join(settings.UPLOAD_DIR, relative_path)
    return file_path if os.path.exists(file_path) else None


def _call_gemini(
    prompt: str,
    attachments: Optional[List[Dict[str, str]]] = None,
    system_prompt: Optional[str] = None,
) -> str:
    """同步调用 Google Gemini API。

    视频附件先经 FFmpeg 压缩（480p/2fps），再通过 client.files.upload() 上传，避免 token 超限。
    """
    from google import genai

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    contents = []
    if system_prompt:
        contents.append(system_prompt)

    # 用于清理临时压缩文件
    temp_files: List[str] = []

    if attachments:
        for att in attachments:
            file_path = _url_to_path(att["url"])
            if file_path:
                mime = att.get("type", "")
                # 视频文件先压缩再上传
                if mime.startswith("video/"):
                    compressed = file_path + ".compressed.mp4"
                    if _compress_video_for_gemini(file_path, compressed):
                        file_path = compressed
                        temp_files.append(compressed)

                uploaded = client.files.upload(file=file_path)

                # 视频等大文件上传后需要等待 Google 服务端处理完成
                import time
                max_wait = 120  # 最多等 120 秒
                waited = 0
                while uploaded.state == "PROCESSING" and waited < max_wait:
                    time.sleep(2)
                    waited += 2
                    uploaded = client.files.get(name=uploaded.name)

                if uploaded.state == "FAILED":
                    raise Exception(f"File processing failed: {uploaded.name}")

                contents.append(uploaded)
            else:
                contents.append(f"[附件: {att.get('type', 'unknown')} {att['url']}]")

    contents.append(prompt)

    try:
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
        )
        return response.text
    finally:
        # 清理临时压缩文件
        for temp in temp_files:
            try:
                os.remove(temp)
            except Exception:
                pass


async def _process_generation(
    job_id: str,
    prompt: str,
    attachments: Optional[List[Dict[str, str]]] = None,
    system_prompt: Optional[str] = None,
) -> None:
    """后台任务：调用 Gemini 并更新任务状态。"""
    try:
        _jobs[job_id]["status"] = "processing"
        _jobs[job_id]["progress"] = 30

        result_text = await asyncio.to_thread(_call_gemini, prompt, attachments, system_prompt)

        _jobs[job_id]["status"] = "completed"
        _jobs[job_id]["progress"] = 100
        _jobs[job_id]["result"] = {
            "content": result_text,
            "model": settings.GEMINI_MODEL,
        }
    except Exception as exc:
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["error"] = str(exc)


@router.post("/generate")
async def generate_gemini_content(
    payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
):
    """启动 Gemini AI 生成任务。"""
    _ensure_configured()

    prompt = payload.get("prompt", "")
    if not prompt and not payload.get("attachments"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="prompt or attachments is required",
        )

    attachments = payload.get("attachments")
    system_prompt = payload.get("system_prompt")
    job_id = str(uuid.uuid4())

    _jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "progress": 0,
        "prompt": prompt,
        "system_prompt": system_prompt,
        "attachments": attachments,
        "result": None,
        "error": None,
        "created_by": getattr(current_user, "id", None),
    }

    background_tasks.add_task(
        _process_generation, job_id, prompt, attachments, system_prompt
    )

    return {
        "status": "pending",
        "job_id": job_id,
        "message": "Generation job started",
    }


@router.get("/status/{job_id}")
async def get_generation_status(
    job_id: str,
    current_user=Depends(get_current_user),
):
    """查询 Gemini AI 生成任务的状态和结果。"""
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


def generate_gemini_sync(prompt: str, attachments: Optional[List[Dict[str, str]]] = None) -> str:
    """同步调用 Gemini（供 submissions 等直接调用）。"""
    return _call_gemini(prompt, attachments)
