from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
from typing import List

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_role
from app.models.models import TestTask, TestTemplate
from app.schemas.schemas import TestTaskCreate, TestTaskUpdate, TestTaskResponse
from app.core.socket import broadcast_event

router = APIRouter()


@router.get("", response_model=List[TestTaskResponse])
async def list_tasks(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    if current_user.role == "tester":
        # Tester 只能看到已发布且对自己可见的任务
        result = await db.execute(
            select(TestTask)
            .where(TestTask.status == "published")
            .options(selectinload(TestTask.template))
            .order_by(desc(TestTask.created_at))
        )
        tasks = result.scalars().all()
        visible = []
        for task in tasks:
            if not task.assignees or current_user.id in task.assignees:
                visible.append(task)
        return visible

    result = await db.execute(
        select(TestTask)
        .options(selectinload(TestTask.template))
        .order_by(desc(TestTask.created_at))
    )
    return result.scalars().all()


@router.post("", response_model=TestTaskResponse)
async def create_task(
    payload: TestTaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: TestTask = Depends(require_role("admin")),
):
    template_result = await db.execute(
        select(TestTemplate).where(TestTemplate.id == payload.template_id)
    )
    if not template_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")

    task = TestTask(
        title=payload.title,
        description=payload.description,
        template_id=payload.template_id,
        status="draft",
        assignees=payload.assignees,
        deadline=payload.deadline,
        created_by=current_user.id,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TestTaskResponse)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: TestTask = Depends(get_current_user),
):
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template))
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.put("/{task_id}", response_model=TestTaskResponse)
async def update_task(
    task_id: int,
    payload: TestTaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: TestTask = Depends(require_role("admin")),
):
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template))
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    old_status = task.status
    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(task, key, value)

    await db.commit()
    await db.refresh(task)

    if old_status != "published" and task.status == "published":
        await broadcast_event("task:published", {"task_id": task.id, "title": task.title})

    return task


@router.delete("/{task_id}")
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: TestTask = Depends(require_role("admin")),
):
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template))
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    await db.delete(task)
    await db.commit()
    return {"message": "Task deleted"}
