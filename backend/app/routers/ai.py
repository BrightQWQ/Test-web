from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from typing import Any, Dict

from app.dependencies.auth import get_current_user
from app.services.ai_service import (
    ensure_configured,
    create_job,
    process_ai_generation,
    get_job,
    call_qwen,
)

router = APIRouter()


@router.post("/generate")
async def generate_ai_content(
    payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
):
    """启动 Qwen AI 生成任务。

    接收 prompt 和可选的附件列表，创建异步任务后返回 job_id。
    前端需通过 /status/{job_id} 轮询获取结果。
    """
    ensure_configured("qwen")

    prompt = payload.get("prompt", "")
    if not prompt and not payload.get("attachments"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="prompt or attachments is required",
        )

    attachments = payload.get("attachments")
    system_prompt = payload.get("system_prompt")
    job_id = create_job(
        "qwen",
        getattr(current_user, "id", None),
        prompt=prompt,
        system_prompt=system_prompt,
        attachments=attachments,
    )

    background_tasks.add_task(
        process_ai_generation,
        job_id,
        "qwen",
        call_qwen,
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
    """查询 AI 生成任务的状态和结果。"""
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
