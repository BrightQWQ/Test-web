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
from app.services.audit_service import log_audit

router = APIRouter()


@router.get("", response_model=List[TestTaskResponse])
async def list_tasks(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """获取任务列表。

    - Admin/Viewer：返回全部任务（含关联模板）。
    - Tester：仅返回已发布（published）且指派给该测试员的任务。
      assignees 为空数组时表示全员可见。
    """
    if current_user.role == "tester":
        result = await db.execute(
            select(TestTask)
            .where(TestTask.status == "published")
            .options(selectinload(TestTask.template), selectinload(TestTask.zone))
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
        .options(selectinload(TestTask.template), selectinload(TestTask.zone))
        .order_by(desc(TestTask.created_at))
    )
    return result.scalars().all()


@router.post("", response_model=TestTaskResponse)
async def create_task(
    payload: TestTaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: TestTask = Depends(require_role("admin")),
):
    """创建测试任务（初始状态为 draft）。

    Admin 在任务管理页面发布任务时调用，需指定关联的模板 ID。
    """
    template_result = await db.execute(
        select(TestTemplate).where(TestTemplate.id == payload.template_id)
    )
    if not template_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")

    task = TestTask(
        title=payload.title,
        description=payload.description,
        template_id=payload.template_id,
        zone_id=payload.zone_id,
        status="draft",
        assignees=payload.assignees,
        repeatable=payload.repeatable,
        deadline=payload.deadline,
        created_by=current_user.id,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # 重新查询以预加载关系（refresh 不会预加载 selectinload）
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task.id)
        .options(selectinload(TestTask.template), selectinload(TestTask.zone))
    )
    task = result.scalar_one()
    return task


@router.get("/{task_id}", response_model=TestTaskResponse)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: TestTask = Depends(get_current_user),
):
    """获取单个任务详情（含关联模板信息）。"""
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template), selectinload(TestTask.zone))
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
    """更新任务。

    仅 Admin 可调用。若任务状态从 draft 变为 published，
    会自动触发 Socket.io 广播 `task:published` 事件，前端收到后弹出 Toast 通知。
    """
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template), selectinload(TestTask.zone))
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

    # 重新查询以预加载关系（refresh 不会预加载 selectinload）
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template), selectinload(TestTask.zone))
    )
    task = result.scalar_one()

    # 任务首次发布时，向所有在线客户端广播通知
    if old_status != "published" and task.status == "published":
        await broadcast_event("task:published", {"task_id": task.id, "title": task.title})

    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: TestTask = Depends(require_role("admin")),
):
    """删除任务。仅 Admin 可调用。"""
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template), selectinload(TestTask.zone))
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    await log_audit(
        db,
        "delete_task",
        current_user.id,
        task_id=task.id,
        title=task.title,
        template_id=task.template_id,
        zone_id=task.zone_id,
    )

    await db.delete(task)
    await db.commit()
    return None
