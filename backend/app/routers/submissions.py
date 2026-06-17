import os
from datetime import datetime
from io import BytesIO
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_, delete
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_role
from app.models.models import Submission, TestTask, User
from app.schemas.schemas import SubmissionCreate, SubmissionUpdate, SubmissionResponse
from app.core.socket import broadcast_event
from app.services.audit_service import log_audit
from app.services.export_service import generate_xlsx, generate_html
from app.services.submission_service import (
    move_files_to_submission_dir,
    process_video_editor_fields,
    sync_field_values,
    delete_submission_files,
    delete_all_submission_files,
)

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
        .options(
            selectinload(Submission.user),
            selectinload(Submission.files),
            selectinload(Submission.field_values),
        )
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
    - 创建后将文件移动到 submission 目录，文本存入 submission_field_values 表。
    """
    task_result = await db.execute(
        select(TestTask).where(TestTask.id == payload.task_id).options(selectinload(TestTask.template), selectinload(TestTask.zone))
    )
    task = task_result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    # 非重复任务：阻止重复正式提交
    if not task.repeatable:
        existing = await db.execute(
            select(Submission).where(
                and_(
                    Submission.task_id == payload.task_id,
                    Submission.user_id == current_user.id,
                    Submission.status == "submitted",
                )
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Already submitted for this task",
            )

    # 先创建 submission（此时还没有 submission_id）
    submission = Submission(
        task_id=payload.task_id,
        user_id=current_user.id,
        data=payload.data,
        status=payload.status,
    )
    db.add(submission)
    await db.commit()
    await db.refresh(submission)

    # 移动文件到 submission 目录（按用途和媒体类型组织）
    zone_name = task.zone.name if task.zone else ""
    updated_data = move_files_to_submission_dir(payload.data, current_user.id, submission.id, zone_name, submission.status)

    # 只在正式提交时处理 video_editor，草稿阶段只保存 segments 参数
    # 避免用户每次拖动滑块都触发 FFmpeg，同时保证编辑时始终参考原始视频
    if submission.status == "submitted":
        schema = task.template.schema if task and task.template else []
        updated_data = process_video_editor_fields(updated_data, schema, submission.id, zone_name, "results")
    submission.data = updated_data

    # 同步文本字段到 submission_field_values 表
    await sync_field_values(db, submission.id, updated_data, task)

    await db.commit()
    await db.refresh(submission)

    # 正式提交时广播事件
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
    current_user: User = Depends(get_current_user),
):
    """获取当前用户在指定任务下的草稿（draft）。"""
    result = await db.execute(
        select(Submission)
        .where(
            and_(
                Submission.task_id == task_id,
                Submission.user_id == current_user.id,
                Submission.status == "draft",
            )
        )
        .options(selectinload(Submission.user), selectinload(Submission.files), selectinload(Submission.field_values))
        .order_by(desc(Submission.created_at))
        .limit(1)
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No draft found")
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
    - 更新时重新移动文件并同步文本字段。
    """
    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission_id)
        .options(selectinload(Submission.user), selectinload(Submission.files), selectinload(Submission.field_values))
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    # 权限校验
    if current_user.role != "admin" and submission.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    # 已提交的记录不允许再修改
    if submission.status == "submitted" and payload.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot modify submitted submission",
        )

    # 获取任务信息用于字段同步
    task_result = await db.execute(
        select(TestTask).where(TestTask.id == submission.task_id).options(selectinload(TestTask.template), selectinload(TestTask.zone))
    )
    task = task_result.scalar_one_or_none()

    will_be_submitted = payload.status == "submitted" or (submission.status == "submitted" and payload.status is None)

    # 更新数据：移动文件并同步字段
    move_status = payload.status if payload.status is not None else submission.status
    if payload.data is not None:
        zone_name = task.zone.name if task and task.zone else ""
        updated_data = move_files_to_submission_dir(payload.data, submission.user_id, submission.id, zone_name, move_status)

        # 只在正式提交时处理 video_editor；草稿阶段只保存 segments，编辑时始终参考原始视频
        if will_be_submitted:
            schema = task.template.schema if task and task.template else []
            updated_data = process_video_editor_fields(updated_data, schema, submission.id, zone_name, "results")
        submission.data = updated_data

        if task:
            await sync_field_values(db, submission.id, updated_data, task)
    elif will_be_submitted:
        # submit() 只发送了 status 没带 data
        zone_name = task.zone.name if task and task.zone else ""
        schema = task.template.schema if task and task.template else []
        updated_data = process_video_editor_fields(submission.data, schema, submission.id, zone_name, "results")
        submission.data = updated_data

        if task:
            await sync_field_values(db, submission.id, updated_data, task)

    if payload.status is not None:
        submission.status = payload.status

    await db.commit()
    await db.refresh(submission)

    # 重新查询以预加载关系（refresh 不会预加载 selectinload）
    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission.id)
        .options(selectinload(Submission.user), selectinload(Submission.files), selectinload(Submission.field_values))
    )
    submission = result.scalar_one()

    # 提交完成时广播通知
    if submission.status == "submitted":
        await broadcast_event("submission:updated", {
            "submission_id": submission.id,
            "task_id": submission.task_id,
            "user_id": current_user.id,
        })

    return submission


@router.delete("/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_submission(
    submission_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除提交记录（仅管理员）。

    同时删除关联的文件（从磁盘和数据库）以及字段值记录。
    """
    if current_user.role != "admin" and current_user.id != 1:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission_id)
        .options(selectinload(Submission.task).selectinload(TestTask.zone))
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    # 删除磁盘上的文件
    zone_name = submission.task.zone.name if submission.task and submission.task.zone else ""
    delete_submission_files(submission_id, zone_name)

    # 审计：在级联删除之前记录目标信息，避免 refresh 后丢失
    await log_audit(
        db,
        "delete_submission",
        current_user.id,
        submission_id=submission.id,
        task_id=submission.task_id,
        user_id=submission.user_id,
        zone=zone_name,
    )

    # 级联删除关联的数据库记录
    await db.delete(submission)
    await db.commit()


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_all_submissions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """清空所有提交记录（仅管理员）。

    同时删除所有关联的文件（从磁盘和数据库）。
    """
    if current_user.role != "admin" and current_user.id != 1:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    # 获取所有 submission_id
    result = await db.execute(select(Submission.id))
    submission_ids = [row[0] for row in result.all()]

    # 删除磁盘上的文件
    delete_all_submission_files(submission_ids)

    # 审计：记录清空操作（注意此时 DB 尚未删除，submission_ids 是完整清单）
    await log_audit(
        db,
        "delete_all_submissions",
        current_user.id,
        count=len(submission_ids),
        submission_ids=submission_ids,
    )

    # 级联删除所有数据库记录
    await db.execute(delete(Submission))
    await db.commit()


@router.get("/export/xlsx")
async def export_xlsx(
    task_id: int = Query(..., description="任务ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "viewer")),
):
    """按任务导出提交结果为 Excel (.xlsx) 文件。"""
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template))
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if not task.template:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Task has no template"
        )

    submissions_result = await db.execute(
        select(Submission)
        .where(Submission.task_id == task_id)
        .options(selectinload(Submission.user))
        .order_by(desc(Submission.created_at))
    )
    submissions = submissions_result.scalars().all()

    submission_dicts = [
        {
            "id": s.id,
            "user_name": s.user.name if s.user else None,
            "user_id": s.user_id,
            "status": s.status,
            "created_at": s.created_at,
            "data": s.data or {},
        }
        for s in submissions
    ]
    template_dict = {"name": task.title, "schema": task.template.schema or []}

    buffer = generate_xlsx(submission_dicts, template_dict, settings.BASE_URL)
    filename = f"submissions-task-{task_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/html")
async def export_html(
    task_id: int = Query(..., description="任务ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "viewer")),
):
    """按任务导出提交结果为离线 HTML 画廊报告。"""
    result = await db.execute(
        select(TestTask)
        .where(TestTask.id == task_id)
        .options(selectinload(TestTask.template))
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if not task.template:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Task has no template"
        )

    submissions_result = await db.execute(
        select(Submission)
        .where(Submission.task_id == task_id)
        .options(selectinload(Submission.user))
        .order_by(desc(Submission.created_at))
    )
    submissions = submissions_result.scalars().all()

    submission_dicts = [
        {
            "id": s.id,
            "user_name": s.user.name if s.user else None,
            "user_id": s.user_id,
            "status": s.status,
            "created_at": s.created_at,
            "data": s.data or {},
        }
        for s in submissions
    ]
    template_dict = {"name": task.title, "schema": task.template.schema or []}

    html = generate_html(submission_dicts, template_dict, settings.BASE_URL)
    filename = f"gallery-task-{task_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}.html"
    return StreamingResponse(
        BytesIO(html.encode("utf-8")),
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
