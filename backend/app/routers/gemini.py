from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from typing import Any, Dict, List, Optional

from app.dependencies.auth import get_current_user
from app.services.ai_service import (
    ensure_configured,
    create_job,
    process_ai_generation,
    get_job,
    call_gemini,
)

router = APIRouter()


@router.post("/generate")
async def generate_gemini_content(
    payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
):
    """启动 Gemini AI 生成任务。"""
    ensure_configured("gemini")

    prompt = payload.get("prompt", "")
    if not prompt and not payload.get("attachments"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="prompt or attachments is required",
        )

    attachments = payload.get("attachments")
    system_prompt = payload.get("system_prompt")
    job_id = create_job(
        "gemini",
        getattr(current_user, "id", None),
        prompt=prompt,
        system_prompt=system_prompt,
        attachments=attachments,
    )

    background_tasks.add_task(
        process_ai_generation,
        job_id,
        "gemini",
        call_gemini,
        prompt,
        attachments,
        system_prompt,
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


def generate_gemini_sync(prompt: str, attachments: Optional[List[Dict[str, str]]] = None) -> str:
    """同步调用 Gemini（供外部直接调用）。"""
    return call_gemini(prompt, attachments)
