import asyncio
import base64
import logging
import os
import time
import uuid
from typing import Any, Dict, List, Optional, Callable

from fastapi import HTTPException, status

from app.core.config import settings
from app.utils.video import compress_video_for_gemini

logger = logging.getLogger("ai_service")

# 全局内存任务存储（所有 AI 路由共享）
# TODO: 生产环境应替换为 Redis 或数据库表，以支持多实例
_jobs: Dict[str, Dict[str, Any]] = {}


def get_job_store() -> Dict[str, Dict[str, Any]]:
    """获取全局任务存储（用于测试或外部访问）。"""
    return _jobs


def create_job(
    job_type: str,
    current_user_id: Optional[int],
    **extra_fields: Any,
) -> str:
    """创建新的任务记录，返回 job_id。"""
    job_id = str(uuid.uuid4())
    _jobs[job_id] = {
        "job_id": job_id,
        "job_type": job_type,
        "status": "pending",
        "progress": 0,
        "result": None,
        "error": None,
        "created_by": current_user_id,
        **extra_fields,
    }
    return job_id


def update_job_status(
    job_id: str,
    status: str,
    progress: Optional[int] = None,
    result: Optional[Dict[str, Any]] = None,
    error: Optional[str] = None,
) -> None:
    """更新任务状态。"""
    job = _jobs.get(job_id)
    if not job:
        return
    job["status"] = status
    if progress is not None:
        job["progress"] = progress
    if result is not None:
        job["result"] = result
    if error is not None:
        job["error"] = error


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    """获取任务详情。"""
    return _jobs.get(job_id)


def ensure_configured(provider: str) -> None:
    """统一 AI 配置检查。

    provider: "qwen" | "gemini" | "lyria"
    """
    configs = {
        "qwen": {
            "enable": settings.QWEN_ENABLE,
            "key": settings.QWEN_API_KEY,
            "placeholder": "your-qwen-api-key-here",
            "name": "Qwen",
        },
        "gemini": {
            "enable": settings.GEMINI_ENABLE,
            "key": settings.GEMINI_API_KEY,
            "placeholder": "your-gemini-api-key-here",
            "name": "Gemini",
        },
        "lyria": {
            "enable": settings.LYRIA_ENABLE,
            "key": settings.LYRIA_API_KEY,
            "placeholder": "your-api-key-here",
            "name": "Lyria",
        },
    }

    config = configs.get(provider)
    if not config:
        raise ValueError(f"Unknown provider: {provider}")

    if not config["enable"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{config['name']} generation is disabled.",
        )
    if not config["key"] or config["key"] == config["placeholder"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{config['name']}_API_KEY is not configured.",
        )


def url_to_base64(url: str) -> Optional[str]:
    """将本地文件 URL 转为 base64 data URI。

    Dashscope 和 Gemini 都无法直接访问本地 localhost URL，
    因此后端读取本地文件内容，转为 base64 后传给多模态 API。
    """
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


def url_to_path(url: str) -> Optional[str]:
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


# ============= Qwen 调用封装 =============

def _build_multimodal_content(
    prompt: str, attachments: Optional[List[Dict[str, str]]] = None
) -> list:
    """构建多模态消息内容（支持图片/视频附件）。"""
    content: list = []

    if attachments:
        for att in attachments:
            mime = att.get("type", "")
            b64_data = url_to_base64(att["url"])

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


def call_qwen(
    prompt: str,
    attachments: Optional[List[Dict[str, str]]] = None,
    system_prompt: Optional[str] = None,
) -> str:
    """同步调用 Dashscope Qwen 多模态 API。

    阻塞 IO 放在线程池中执行，避免阻塞 FastAPI 事件循环。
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

    try:
        return str(response.output.choices[0].message.content[0]["text"])
    except Exception as e:
        raise Exception(f"Failed to parse Qwen response: {e}")


# ============= Gemini 调用封装 =============

def call_gemini(
    prompt: str,
    attachments: Optional[List[Dict[str, str]]] = None,
    system_prompt: Optional[str] = None,
) -> str:
    """同步调用 Google Gemini API。

    视频附件先经 FFmpeg 压缩（480p/2fps），再通过 client.files.upload() 上传，避免 token 超限。
    注意：此函数在线程池中执行，内部 time.sleep 不会阻塞主事件循环，但会占用线程池资源。
    """
    from google import genai

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    contents = []

    temp_files: List[str] = []

    if attachments:
        total = len(attachments)
        for idx, att in enumerate(attachments, 1):
            att_url = att.get("url", "")
            mime = att.get("type", "")
            logger.info(f"处理附件 {idx}/{total}: type={mime or 'unknown'}, url={att_url}")

            file_path = url_to_path(att_url)
            if not file_path:
                # URL 无法解析为本地文件时必须报错，
                # 否则 Gemini 会拿到 URL 字符串当文本，用户不知道视频没生效
                raise FileNotFoundError(
                    f"附件无法解析为本地文件: {att_url}。请确认文件已上传且路径正确。"
                )

            if mime.startswith("video/"):
                compressed = file_path + ".compressed.mp4"
                t0 = time.monotonic()
                if compress_video_for_gemini(file_path, compressed):
                    elapsed = time.monotonic() - t0
                    orig_size = os.path.getsize(file_path)
                    new_size = os.path.getsize(compressed)
                    logger.info(
                        f"压缩完成 耗时={elapsed:.1f}s, "
                        f"{orig_size // 1024}KB → {new_size // 1024}KB"
                    )
                    file_path = compressed
                    temp_files.append(compressed)
                else:
                    logger.warning(
                        f"压缩失败，使用原文件上传（可能导致 token 超限）: {file_path}"
                    )

            # 上传 + 等待 ACTIVE，FAILED 时重试（Google 偶尔抽风）
            max_attempts = 3
            uploaded = None
            for attempt in range(1, max_attempts + 1):
                uploaded = client.files.upload(file=file_path)
                logger.info(
                    f"上传完成 attempt={attempt}/{max_attempts}: "
                    f"name={uploaded.name}, state={uploaded.state}"
                )

                # 视频等大文件上传后需要等待 Google 服务端处理完成
                max_wait = 120
                waited = 0
                while uploaded.state == "PROCESSING" and waited < max_wait:
                    time.sleep(2)
                    waited += 2
                    uploaded = client.files.get(name=uploaded.name)

                if uploaded.state == "PROCESSING":
                    # 超时不重试：Google 还在处理，重传只会重新排队
                    raise TimeoutError(
                        f"文件处理超时（{max_wait}s）: {uploaded.name}"
                    )
                if uploaded.state == "FAILED":
                    if attempt < max_attempts:
                        logger.warning(
                            f"上传 FAILED，{1}s 后重试: {uploaded.name}"
                        )
                        time.sleep(1)
                        continue
                    raise Exception(
                        f"File processing failed (after {max_attempts} attempts): "
                        f"{uploaded.name}"
                    )

                break  # ACTIVE

            contents.append(uploaded)

    contents.append(prompt)

    try:
        from google.genai import types

        level = (settings.GEMINI_THINKING_LEVEL or "medium").strip().lower()
        if level not in {"low", "medium", "high"}:
            level = "medium"

        logger.info(
            f"调用 Gemini: model={settings.GEMINI_MODEL}, thinking={level}, "
            f"contents_parts={len(contents)}"
        )
        t0 = time.monotonic()
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                thinking_config=types.ThinkingConfig(
                    thinking_level=level,
                )
            ),
        )
        logger.info(f"Gemini 返回 耗时={time.monotonic() - t0:.1f}s")
        return response.text
    finally:
        for temp in temp_files:
            try:
                os.remove(temp)
            except Exception:
                pass


# ============= 统一后台任务处理器 =============

async def process_ai_generation(
    job_id: str,
    provider: str,
    generate_fn: Callable,
    *args: Any,
    **kwargs: Any,
) -> None:
    """统一的后台任务处理包装器。

    provider: "qwen" | "gemini" | "lyria"
    generate_fn: 同步的生成函数
    """
    try:
        update_job_status(job_id, "processing", progress=30)

        result = await asyncio.to_thread(generate_fn, *args, **kwargs)

        update_job_status(job_id, "completed", progress=100, result=result)
    except Exception as exc:
        update_job_status(job_id, "failed", error=str(exc))
