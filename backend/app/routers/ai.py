import asyncio
import base64
import os
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.core.config import settings
from app.dependencies.auth import get_current_user

router = APIRouter()

# In-memory job store（生产环境应替换为 Redis 或数据库表，以支持多实例）
_jobs: Dict[str, Dict[str, Any]] = {}


def _ensure_configured():
    """检查 Qwen AI 配置是否已启用且 API Key 已设置。"""
    if not settings.QWEN_ENABLE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI generation is disabled. Set QWEN_ENABLE=true to enable.",
        )
    if not settings.QWEN_API_KEY or settings.QWEN_API_KEY == "your-qwen-api-key-here":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="QWEN_API_KEY is not configured.",
        )


def _url_to_base64(url: str) -> Optional[str]:
    """将本地文件 URL 转为 base64 data URI。

    Dashscope 无法直接访问本地 localhost URL，因此后端读取本地文件内容，
    转为 base64 后传给多模态 API。
    """
    # 从 URL 中提取文件路径
    if url.startswith("http://") or url.startswith("https://"):
        from urllib.parse import urlparse
        path = urlparse(url).path
    else:
        path = url

    # 去掉 /uploads/ 前缀，得到相对路径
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
        # 根据扩展名推断 MIME 类型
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


def _build_multimodal_content(
    prompt: str, attachments: Optional[List[Dict[str, str]]] = None
) -> list:
    """构建多模态消息内容（支持图片/视频附件）。"""
    content: list = []

    if attachments:
        for att in attachments:
            mime = att.get("type", "")
            b64_data = _url_to_base64(att["url"])

            if mime.startswith("video/") and b64_data:
                content.append({"video": b64_data})
            elif mime.startswith("image/") and b64_data:
                content.append({"image": b64_data})
            else:
                if b64_data:
                    if mime.startswith("video/"):
                        content.append({"video": b64_data})
                    elif mime.startswith("image/"):
                        content.append({"image": b64_data})
                    else:
                        content.append({"text": f"[附件: {att.get('type', 'unknown')}]"})
                else:
                    content.append({"text": f"[附件: {att.get('type', 'unknown')} {att['url']}]"})

    content.append({"text": prompt})
    return content


def _call_qwen(
    prompt: str,
    attachments: Optional[List[Dict[str, str]]] = None,
    system_prompt: Optional[str] = None,
) -> str:
    """同步调用 Dashscope Qwen 多模态 API。

    使用 MultiModalConversation 支持图片/视频输入，阻塞 IO 放在线程池中执行。
    """
    from dashscope import MultiModalConversation

    messages: list[dict[str, Any]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})

    messages.append(
        {
            "role": "user",
            "content": _build_multimodal_content(prompt, attachments),
        }
    )

    response = MultiModalConversation.call(
        model=settings.QWEN_MODEL,
        messages=messages,
        api_key=settings.QWEN_API_KEY,
        max_tokens=settings.QWEN_MAX_TOKENS,
    )

    if response.status_code != 200:
        raise Exception(f"Qwen API error {response.code}: {response.message}")

    # 提取回复文本
    try:
        return str(response.output.choices[0].message.content[0]["text"])
    except Exception as e:
        raise Exception(f"Failed to parse Qwen response: {e}")


async def _process_generation(
    job_id: str,
    prompt: str,
    attachments: Optional[List[Dict[str, str]]] = None,
    system_prompt: Optional[str] = None,
) -> None:
    """后台任务：调用 Qwen 并更新任务状态。"""
    try:
        _jobs[job_id]["status"] = "processing"
        _jobs[job_id]["progress"] = 30

        # 在线程池中执行阻塞的 Dashscope 调用，避免阻塞 FastAPI 事件循环
        result_text = await asyncio.to_thread(_call_qwen, prompt, attachments, system_prompt)

        _jobs[job_id]["status"] = "completed"
        _jobs[job_id]["progress"] = 100
        _jobs[job_id]["result"] = {
            "content": result_text,
            "model": settings.QWEN_MODEL,
        }
    except Exception as exc:
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["error"] = str(exc)


@router.post("/generate")
async def generate_ai_content(
    payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
):
    """启动 AI 生成任务。

    接收 prompt 和可选的附件列表，创建异步任务后返回 job_id。
    前端需通过 /status/{job_id} 轮询获取结果。
    """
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
    """查询 AI 生成任务的状态和结果。"""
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


@router.post("/callback")
async def ai_callback(payload: Dict[str, Any]):
    """预留的 Webhook 回调接口。

    当前仅接受并记录 payload，用于后续接入第三方 AI 平台的异步回调。
    """
    return {
        "received": True,
        "message": "Callback processed",
        "payload_preview": str(payload)[:200],
    }
