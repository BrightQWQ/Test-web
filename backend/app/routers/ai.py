import asyncio
import uuid
from typing import Any, Dict, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.core.config import settings
from app.dependencies.auth import get_current_user

router = APIRouter()

# In-memory job store (replace with Redis / DB table for multi-instance production)
_jobs: Dict[str, Dict[str, Any]] = {}


def _ensure_configured():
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


def _call_qwen(prompt: str, system_prompt: Optional[str] = None) -> str:
    """Synchronous call to Dashscope Qwen API."""
    from dashscope import Generation

    messages: list[dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = Generation.call(
        model=settings.QWEN_MODEL,
        messages=messages,
        api_key=settings.QWEN_API_KEY,
        max_tokens=settings.QWEN_MAX_TOKENS,
        result_format="message",
    )

    if response.status_code != 200:
        raise Exception(f"Qwen API error {response.code}: {response.message}")

    # Extract text from response
    try:
        return str(response.output.choices[0].message.content)
    except Exception as e:
        raise Exception(f"Failed to parse Qwen response: {e}")


async def _process_generation(
    job_id: str,
    prompt: str,
    system_prompt: Optional[str] = None,
) -> None:
    """Background task: call Qwen and update job status."""
    try:
        _jobs[job_id]["status"] = "processing"
        _jobs[job_id]["progress"] = 30

        # Run blocking Dashscope call in a thread pool
        result_text = await asyncio.to_thread(_call_qwen, prompt, system_prompt)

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
    """
    Start an AI generation job using Qwen.

    Request body:
    - prompt (str, required): The user prompt to send to Qwen.
    - system_prompt (str, optional): Optional system instruction.
    """
    _ensure_configured()

    prompt = payload.get("prompt", "")
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="prompt is required",
        )

    system_prompt = payload.get("system_prompt")
    job_id = str(uuid.uuid4())

    _jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "progress": 0,
        "prompt": prompt,
        "system_prompt": system_prompt,
        "result": None,
        "error": None,
        "created_by": getattr(current_user, "id", None),
    }

    background_tasks.add_task(_process_generation, job_id, prompt, system_prompt)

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
    """Query the status and result of a generation job."""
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
    """
    Webhook callback reserved for external AI platforms.

    Currently accepts and logs the payload. If integrating a third-party
    AI service that supports async callbacks, implement processing here.
    """
    return {
        "received": True,
        "message": "Callback processed",
        "payload_preview": str(payload)[:200],
    }
