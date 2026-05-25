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
    task_result = await db.execute(select(TestTask).where(TestTask.id == payload.task_id))
    task = task_result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    # 非重复任务：检查是否已提交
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
    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission_id)
        .options(selectinload(Submission.user), selectinload(Submission.files))
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    if current_user.role != "admin" and submission.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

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

    if submission.status == "submitted":
        await broadcast_event("submission:updated", {
            "submission_id": submission.id,
            "task_id": submission.task_id,
            "user_id": current_user.id,
        })

    return submission
