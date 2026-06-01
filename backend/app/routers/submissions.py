import os
import json
import shutil
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_
from sqlalchemy.orm import selectinload
from typing import List

from app.core.config import settings
from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.models import Submission, TestTask, SubmissionFieldValue, SubmissionFile, User
from app.schemas.schemas import SubmissionCreate, SubmissionUpdate, SubmissionResponse
from app.dependencies.auth import require_role
from app.core.socket import broadcast_event
from app.utils.video import process_video_editor

router = APIRouter()


def _is_file_field(value) -> bool:
    """判断字段值是否为文件类型（支持普通文件和视频编辑器的嵌套结构）。"""
    if not isinstance(value, dict):
        return False
    # 普通文件字段：顶层有 url
    if "url" in value:
        return True
    # video_editor 字段：嵌套的 video 对象有 url
    if "video" in value and isinstance(value["video"], dict) and "url" in value["video"]:
        return True
    return False


def _extract_filename_from_url(url: str) -> str:
    """从 URL 中提取文件名。"""
    return url.split("/")[-1]


def _sanitize_dirname(name: str) -> str:
    """将分区名称清理为安全的目录名。"""
    import re
    return re.sub(r'[^\w\-一-鿿]', '_', name).strip('_') or 'default'


def _move_files_to_submission_dir(data: dict, user_id: int, submission_id: int, zone_name: str = "") -> dict:
    """将文件从用户目录移动到提交目录，更新 URL。

    按分区组织：uploads/{zone_name}/{submission_id}/{filename}
    遍历 data 中的所有字段，识别文件字段（包括 video_editor 嵌套结构），移动文件并更新 URL。
    返回更新后的 data。
    """
    zone_dir = _sanitize_dirname(zone_name) if zone_name else "default"
    updated_data = {}
    for key, value in data.items():
        if _is_file_field(value):
            # 提取 URL（兼容普通文件和视频编辑器嵌套结构）
            if "url" in value:
                old_url = value["url"]
                is_nested = False
            else:
                old_url = value["video"]["url"]
                is_nested = True

            filename = _extract_filename_from_url(old_url)

            # 旧路径：uploads/{user_id}/{filename}
            old_path = os.path.join(settings.UPLOAD_DIR, str(user_id), filename)
            # 新路径：uploads/{zone_dir}/{submission_id}/{filename}
            new_dir = os.path.join(settings.UPLOAD_DIR, zone_dir, str(submission_id))
            new_path = os.path.join(new_dir, filename)

            if os.path.exists(old_path):
                # 源文件存在，执行移动
                os.makedirs(new_dir, exist_ok=True)
                shutil.move(old_path, new_path)
            elif not os.path.exists(new_path):
                # 源文件不存在且目标文件也不存在 → 文件已丢失，保留原 URL 避免死链
                updated_data[key] = value
                continue
            # 否则：文件已在新位置，只需更新 URL

            # 更新 URL 和 filename（保留其他字段）
            updated_value = dict(value)
            new_url = f"/uploads/{zone_dir}/{submission_id}/{filename}"
            if is_nested:
                updated_value["video"] = dict(value["video"])
                updated_value["video"]["url"] = new_url
                updated_value["video"]["filename"] = filename
            else:
                updated_value["url"] = new_url
                updated_value["filename"] = filename
            updated_data[key] = updated_value
        else:
            updated_data[key] = value

    return updated_data


def _process_video_editor_fields(data: dict, schema: list, submission_id: int, zone_name: str = "") -> dict:
    """处理 data 中的 video_editor 字段：裁剪、合并、音频处理。

    根据 template schema 识别 video_editor 类型字段并调用 process_video_editor。
    处理失败时保留原始视频并记录错误（不阻断提交）。
    """
    if not schema:
        return data

    schema_map = {item.get("key", item.get("id", "")): item for item in schema if isinstance(item, dict)}
    updated_data = dict(data)

    for key, value in updated_data.items():
        schema_item = schema_map.get(key, {})
        if schema_item.get("type") == "video_editor" and isinstance(value, dict) and value.get("video"):
            try:
                processed = process_video_editor(value, submission_id, zone_name)
                updated_data[key] = processed
            except Exception as e:
                # 处理失败，保留原始视频，记录错误
                print(f"[video_editor 处理失败] key={key}, error={e}")
                # 保留原值不变

    return updated_data


async def _sync_field_values(
    db: AsyncSession,
    submission_id: int,
    data: dict,
    task: TestTask,
):
    """将表单数据中的文本字段同步到 submission_field_values 表。

    删除旧的字段值记录，重新插入新的。
    """
    # 获取模板 schema 以获取字段标签和类型
    schema = task.template.schema if task.template else []
    if not isinstance(schema, list):
        schema = []

    schema_map = {item.get("key", item.get("id", "")): item for item in schema}

    # 删除旧的字段值
    await db.execute(
        select(SubmissionFieldValue)
        .where(SubmissionFieldValue.submission_id == submission_id)
    )
    from sqlalchemy import delete
    await db.execute(
        delete(SubmissionFieldValue).where(SubmissionFieldValue.submission_id == submission_id)
    )

    # 插入新的字段值
    for key, value in data.items():
        if _is_file_field(value):
            continue  # 文件字段不存入文本表

        schema_item = schema_map.get(key, {})
        field_label = schema_item.get("label", key)
        field_type = schema_item.get("type", "text")

        # 将值序列化为字符串
        if isinstance(value, str):
            field_value = value
        elif isinstance(value, (int, float, bool)):
            field_value = str(value)
        elif value is None:
            field_value = None
        else:
            field_value = json.dumps(value, ensure_ascii=False)

        db.add(SubmissionFieldValue(
            submission_id=submission_id,
            field_key=key,
            field_label=field_label,
            field_type=field_type,
            field_value=field_value,
        ))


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

    # 非重复任务：阻止重复正式提交（只检查是否已有 submitted 记录）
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

    # 移动文件到 submission 目录（按分区组织）
    zone_name = task.zone.name if task.zone else ""
    updated_data = _move_files_to_submission_dir(payload.data, current_user.id, submission.id, zone_name)

    # 处理 video_editor 字段（裁剪 + 合并 + 音频处理）
    schema = task.template.schema if task and task.template else []
    updated_data = _process_video_editor_fields(updated_data, schema, submission.id, zone_name)
    submission.data = updated_data

    # 同步文本字段到 submission_field_values 表
    await _sync_field_values(db, submission.id, updated_data, task)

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

    # 权限校验：非 Admin 只能修改自己的提交
    if current_user.role != "admin" and submission.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    # 已提交的记录不允许再修改（防止篡改正式数据）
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

    # 更新数据：移动文件并同步字段
    if payload.data is not None:
        zone_name = task.zone.name if task and task.zone else ""
        updated_data = _move_files_to_submission_dir(payload.data, submission.user_id, submission.id, zone_name)

        # 处理 video_editor 字段（裁剪 + 合并 + 音频处理）
        schema = task.template.schema if task and task.template else []
        updated_data = _process_video_editor_fields(updated_data, schema, submission.id, zone_name)
        submission.data = updated_data

        if task:
            await _sync_field_values(db, submission.id, updated_data, task)

    if payload.status is not None:
        submission.status = payload.status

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


@router.delete("/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_submission(
    submission_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除提交记录（仅管理员）。

    同时删除关联的文件（从磁盘和数据库）以及字段值记录。
    """
    # 权限校验：admin 角色或超级管理员（ID=1）
    if current_user.role != "admin" and current_user.id != 1:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission_id)
        .options(selectinload(Submission.files), selectinload(Submission.task))
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    # 删除磁盘上的文件（按分区组织的新路径 + 向后兼容旧路径）
    zone_name = submission.task.zone.name if submission.task and submission.task.zone else ""
    zone_dir = _sanitize_dirname(zone_name) if zone_name else "default"
    zone_submission_dir = os.path.join(settings.UPLOAD_DIR, zone_dir, str(submission_id))
    legacy_submission_dir = os.path.join(settings.UPLOAD_DIR, str(submission_id))
    if os.path.exists(zone_submission_dir):
        shutil.rmtree(zone_submission_dir)
    if os.path.exists(legacy_submission_dir):
        shutil.rmtree(legacy_submission_dir)

    # 删除数据库记录（手动清理关联表，因模型未配置 cascade）
    from sqlalchemy import delete
    await db.execute(
        delete(SubmissionFieldValue).where(SubmissionFieldValue.submission_id == submission_id)
    )
    await db.execute(
        delete(SubmissionFile).where(SubmissionFile.submission_id == submission_id)
    )
    await db.execute(
        delete(Submission).where(Submission.id == submission_id)
    )
    await db.commit()


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_all_submissions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """清空所有提交记录（仅管理员）。

    同时删除所有关联的文件（从磁盘和数据库）。
    """
    # 权限校验：admin 角色或超级管理员（ID=1）
    if current_user.role != "admin" and current_user.id != 1:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    # 获取所有 submission_id
    result = await db.execute(select(Submission.id))
    submission_ids = [row[0] for row in result.all()]

    # 删除磁盘上的文件（遍历所有分区目录 + 向后兼容旧路径）
    if os.path.exists(settings.UPLOAD_DIR):
        for entry in os.listdir(settings.UPLOAD_DIR):
            entry_path = os.path.join(settings.UPLOAD_DIR, entry)
            if os.path.isdir(entry_path):
                if entry.isdigit():
                    # 旧路径：uploads/{submission_id}/
                    if int(entry) in submission_ids:
                        shutil.rmtree(entry_path)
                else:
                    # 新路径：uploads/{zone_dir}/{submission_id}/
                    for sub_entry in os.listdir(entry_path):
                        sub_path = os.path.join(entry_path, sub_entry)
                        if sub_entry.isdigit() and int(sub_entry) in submission_ids and os.path.isdir(sub_path):
                            shutil.rmtree(sub_path)

    # 删除数据库记录
    from sqlalchemy import delete
    await db.execute(delete(SubmissionFieldValue))
    await db.execute(delete(SubmissionFile))
    await db.execute(delete(Submission))
    await db.commit()
