from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_
from sqlalchemy.orm import selectinload
from typing import List

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.models import Submission, TestTask
from app.schemas.schemas import SubmissionCreate, SubmissionUpdate, SubmissionResponse
from app.core.socket import broadcast_event

router = APIRouter()


@router.get("", response_model=List[SubmissionResponse])
async def list_submissions(
    task_id: int = None,
    db: AsyncSession = Depends(get_db),
    current_user: Submission = Depends(get_current_user),
):
    """获取提交记录列表。

    - Tester：只返回自己的提交。
    - Admin/Viewer：返回全部，或按 task_id 过滤指定任务的提交。
    """
    query = (
        select(Submission)
        .options(selectinload(Submission.user), selectinload(Submission.files))
        .order_by(desc(Submission.created_at))
    )

    if current_user.role == "tester":
        query = query.where(Submission.user_id == current_user.id)
    elif task_id:
        query = query.where(Submission.task_id == task_id)

    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=SubmissionResponse)
async def create_submission(
    payload: SubmissionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Submission = Depends(get_current_user),
):
    """创建新的提交记录。

     Tester 在任务大厅填写表单后调用。
    - 若任务不可重复（repeatable=false），检查是否已提交过。
    - 状态为 submitted 时触发 Socket.io 广播，通知 Admin 收到新提交。
    """
    task_result = await db.execute(select(TestTask).where(TestTask.id == payload.task_id))
    task = task_result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    # 非重复任务：阻止重复提交
    if not task.repeatable:
        existing = await db.execute(
            select(Submission).where(
                and_(Submission.task_id == payload.task_id, Submission.user_id == current_user.id)
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Already submitted for this task",
            )

    submission = Submission(
        task_id=payload.task_id,
        user_id=current_user.id,
        data=payload.data,
        status=payload.status,
    )
    db.add(submission)
    await db.commit()
    await db.refresh(submission)

    # 正式提交时广播事件，Admin 页面弹出 Toast 通知
    if submission.status == "submitted":
        await broadcast_event("submission:updated", {
            "submission_id": submission.id,
            "task_id": submission.task_id,
            "user_id": current_user.id,
        })

    return submission


@router.get("/task/{task_id}/mine", response_model=SubmissionResponse)
async def get_my_submission(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Submission = Depends(get_current_user),
):
    """获取当前用户在指定任务下的最新提交。"""
    result = await db.execute(
        select(Submission)
        .where(
            and_(Submission.task_id == task_id, Submission.user_id == current_user.id)
        )
        .options(selectinload(Submission.user), selectinload(Submission.files))
        .order_by(desc(Submission.created_at))
        .limit(1)
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No submission found")
    return submission


@router.put("/{submission_id}", response_model=SubmissionResponse)
async def update_submission(
    submission_id: int,
    payload: SubmissionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Submission = Depends(get_current_user),
):
    """更新提交记录。

    - 普通用户只能修改自己的提交；Admin 可修改全部。
    - 已正式提交（submitted）的记录不能再修改（除非改回 draft）。
    - 状态变为 submitted 时触发 Socket.io 广播。
    """
    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission_id)
        .options(selectinload(Submission.user), selectinload(Submission.files))
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    # 权限校验：非 Admin 只能修改自己的提交
    if current_user.role != "admin" and submission.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    # 已提交的记录不允许再修改（防止篡改正式数据）
    if submission.status == "submitted" and payload.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot modify submitted submission",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(submission, key, value)

    await db.commit()
    await db.refresh(submission)

    # 提交完成时广播通知
    if submission.status == "submitted":
        await broadcast_event("submission:updated", {
            "submission_id": submission.id,
            "task_id": submission.task_id,
            "user_id": current_user.id,
        })

    return submission
