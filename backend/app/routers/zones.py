from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
from typing import List

from app.core.database import get_db
from app.dependencies.auth import require_role, get_current_user
from app.models.models import Zone, TestTask
from app.schemas.schemas import ZoneCreate, ZoneUpdate, ZoneResponse, TestTaskResponse
from app.services.audit_service import log_audit

router = APIRouter()


@router.get("", response_model=List[ZoneResponse])
async def list_zones(
    db: AsyncSession = Depends(get_db),
    _ = Depends(require_role("admin")),
):
    """获取所有分区列表。"""
    result = await db.execute(
        select(Zone).order_by(desc(Zone.created_at))
    )
    return result.scalars().all()


@router.post("", response_model=ZoneResponse, status_code=status.HTTP_201_CREATED)
async def create_zone(
    payload: ZoneCreate,
    db: AsyncSession = Depends(get_db),
    _ = Depends(require_role("admin")),
):
    """创建新分区。"""
    zone = Zone(
        name=payload.name,
        description=payload.description,
    )
    db.add(zone)
    await db.commit()
    await db.refresh(zone)
    return zone


@router.put("/{zone_id}", response_model=ZoneResponse)
async def update_zone(
    zone_id: int,
    payload: ZoneUpdate,
    db: AsyncSession = Depends(get_db),
    _ = Depends(require_role("admin")),
):
    """更新分区信息。"""
    result = await db.execute(select(Zone).where(Zone.id == zone_id))
    zone = result.scalar_one_or_none()
    if not zone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Zone not found")

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(zone, key, value)

    await db.commit()
    await db.refresh(zone)
    return zone


@router.delete("/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_zone(
    zone_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_role("admin")),
):
    """删除分区。

    删除后，关联的任务 zone_id 会被自动设为 NULL（数据库外键 ON DELETE SET NULL）。
    """
    result = await db.execute(select(Zone).where(Zone.id == zone_id))
    zone = result.scalar_one_or_none()
    if not zone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Zone not found")

    await log_audit(
        db,
        "delete_zone",
        current_user.id,
        zone_id=zone.id,
        name=zone.name,
    )

    await db.delete(zone)
    await db.commit()
    return None


@router.get("/{zone_id}/tasks", response_model=List[TestTaskResponse])
async def get_zone_tasks(
    zone_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """获取指定分区下的任务列表。"""
    result = await db.execute(
        select(TestTask)
        .where(TestTask.zone_id == zone_id)
        .options(selectinload(TestTask.template))
        .order_by(desc(TestTask.created_at))
    )
    tasks = result.scalars().all()

    if current_user.role == "tester":
        visible = []
        for task in tasks:
            if task.status == "published" and (not task.assignees or current_user.id in task.assignees):
                visible.append(task)
        return visible

    return tasks
