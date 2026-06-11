import json
import os
import re
import shutil
from typing import Optional

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.models import SubmissionFieldValue
from app.utils.video import process_video_editor


def is_file_field(value) -> bool:
    """判断字段值是否为文件类型（支持普通文件和视频编辑器的嵌套结构）。"""
    if not isinstance(value, dict):
        return False
    if "url" in value:
        return True
    if "video" in value and isinstance(value["video"], dict) and "url" in value["video"]:
        return True
    return False


def extract_filename_from_url(url: str) -> str:
    """从 URL 中提取文件名。"""
    return url.split("/")[-1]


def sanitize_dirname(name: str) -> str:
    """将分区名称清理为安全的目录名。"""
    return re.sub(r"[^\w\-一-鿿]", "_", name).strip("_") or "default"


def get_media_type_dir(content_type: str) -> str:
    """根据 MIME 类型返回媒体类型目录名。"""
    if content_type.startswith("video/"):
        return "video"
    if content_type.startswith("audio/"):
        return "audio"
    if content_type.startswith("image/"):
        return "image"
    return "other"


def move_files_to_submission_dir(
    data: dict, user_id: int, submission_id: int, zone_name: str = "", status: str = "draft"
) -> dict:
    """将文件从用户上传目录移动到提交目录，更新 URL。

    按用途（drafts/results）和媒体类型（video/audio/image/other）组织：
    源路径：uploads/{media_type}/{user_id}/{filename}
    目标路径：{purpose}/{media_type}/{zone_dir}/{submission_id}/{filename}
    """
    zone_dir = sanitize_dirname(zone_name) if zone_name else "default"
    purpose = "drafts" if status == "draft" else "results"
    updated_data = {}

    for key, value in data.items():
        if is_file_field(value):
            # 提取文件信息和判断是否为嵌套结构
            if "url" in value:
                file_info = value
                is_nested = False
            else:
                file_info = value.get("video", {})
                is_nested = True

            old_url = file_info.get("url", "")
            if not old_url:
                updated_data[key] = value
                continue

            content_type = file_info.get("type", "application/octet-stream")
            media_type = get_media_type_dir(content_type)
            filename = extract_filename_from_url(old_url)

            # 源路径：uploads/{media_type}/{user_id}/{filename}
            old_path = os.path.join(settings.UPLOAD_DIR, "uploads", media_type, str(user_id), filename)

            # 兼容：文件可能在 drafts/ 下（之前保存过草稿，现在提交）
            if not os.path.exists(old_path):
                draft_path = os.path.join(settings.UPLOAD_DIR, "drafts", media_type, zone_dir, str(submission_id), filename)
                if os.path.exists(draft_path):
                    old_path = draft_path

            # 兼容旧格式（上传端点尚未更新时）
            if not os.path.exists(old_path):
                legacy_path = os.path.join(settings.UPLOAD_DIR, str(user_id), filename)
                if os.path.exists(legacy_path):
                    old_path = legacy_path

            # 目标路径：{purpose}/{media_type}/{zone_dir}/{submission_id}/{filename}
            new_dir = os.path.join(settings.UPLOAD_DIR, purpose, media_type, zone_dir, str(submission_id))
            new_path = os.path.join(new_dir, filename)

            if os.path.exists(old_path):
                if old_path != new_path:
                    os.makedirs(new_dir, exist_ok=True)
                    shutil.copy2(old_path, new_path)
                    try:
                        os.remove(old_path)
                    except PermissionError:
                        pass
            elif not os.path.exists(new_path):
                updated_data[key] = value
                continue

            updated_value = dict(value)
            new_url = f"/uploads/{purpose}/{media_type}/{zone_dir}/{submission_id}/{filename}"
            if is_nested:
                updated_value["video"] = dict(file_info)
                updated_value["video"]["url"] = new_url
                updated_value["video"]["filename"] = filename
            else:
                updated_value["url"] = new_url
                updated_value["filename"] = filename
            updated_data[key] = updated_value
        else:
            updated_data[key] = value

    return updated_data


def process_video_editor_fields(
    data: dict, schema: list, submission_id: int, zone_name: str = "", purpose: str = "results"
) -> dict:
    """处理 data 中的 video_editor 字段：裁剪、合并、音频处理。"""
    if not schema:
        return data

    schema_map = {
        item.get("key", item.get("id", "")): item
        for item in schema if isinstance(item, dict)
    }
    updated_data = dict(data)

    for key, value in updated_data.items():
        schema_item = schema_map.get(key, {})
        if schema_item.get("type") == "video_editor" and isinstance(value, dict) and value.get("video"):
            try:
                processed = process_video_editor(value, submission_id, zone_name, purpose)
                updated_data[key] = processed
            except Exception as e:
                logging.getLogger("submission").error(
                    "video_editor 处理失败", extra={"key": key, "error": str(e)}
                )

    return updated_data


async def sync_field_values(
    db: AsyncSession,
    submission_id: int,
    data: dict,
    task,
):
    """将表单数据中的文本字段同步到 submission_field_values 表。"""
    schema = task.template.schema if task.template else []
    if not isinstance(schema, list):
        schema = []

    schema_map = {item.get("key", item.get("id", "")): item for item in schema if isinstance(item, dict)}

    await db.execute(
        delete(SubmissionFieldValue).where(SubmissionFieldValue.submission_id == submission_id)
    )

    for key, value in data.items():
        if is_file_field(value):
            continue

        schema_item = schema_map.get(key, {})
        field_label = schema_item.get("label", key)
        field_type = schema_item.get("type", "text")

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


def delete_submission_files(submission_id: int, zone_name: str = "") -> None:
    """删除提交关联的磁盘文件。支持新旧两种路径格式。"""
    zone_dir = sanitize_dirname(zone_name) if zone_name else "default"

    # 删除新路径下的文件（drafts 和 results）
    for purpose in ["drafts", "results"]:
        for media_type in ["video", "audio", "image", "other"]:
            submission_dir = os.path.join(settings.UPLOAD_DIR, purpose, media_type, zone_dir, str(submission_id))
            if os.path.exists(submission_dir):
                shutil.rmtree(submission_dir)

    # 兼容旧路径格式
    zone_submission_dir = os.path.join(settings.UPLOAD_DIR, zone_dir, str(submission_id))
    legacy_submission_dir = os.path.join(settings.UPLOAD_DIR, str(submission_id))

    if os.path.exists(zone_submission_dir):
        shutil.rmtree(zone_submission_dir)
    if os.path.exists(legacy_submission_dir):
        shutil.rmtree(legacy_submission_dir)


def delete_all_submission_files(submission_ids: list[int]) -> None:
    """批量删除多个提交的磁盘文件。"""
    if not os.path.exists(settings.UPLOAD_DIR):
        return

    # 删除新路径下的文件
    for purpose in ["drafts", "results"]:
        purpose_dir = os.path.join(settings.UPLOAD_DIR, purpose)
        if not os.path.exists(purpose_dir):
            continue
        for media_type in os.listdir(purpose_dir):
            media_dir = os.path.join(purpose_dir, media_type)
            if not os.path.isdir(media_dir):
                continue
            for zone in os.listdir(media_dir):
                zone_dir = os.path.join(media_dir, zone)
                if not os.path.isdir(zone_dir):
                    continue
                for sub_entry in os.listdir(zone_dir):
                    sub_path = os.path.join(zone_dir, sub_entry)
                    if sub_entry.isdigit() and int(sub_entry) in submission_ids and os.path.isdir(sub_path):
                        shutil.rmtree(sub_path)

    # 兼容旧路径
    for entry in os.listdir(settings.UPLOAD_DIR):
        entry_path = os.path.join(settings.UPLOAD_DIR, entry)
        if not os.path.isdir(entry_path):
            continue

        if entry.isdigit():
            if int(entry) in submission_ids:
                shutil.rmtree(entry_path)
        else:
            for sub_entry in os.listdir(entry_path):
                sub_path = os.path.join(entry_path, sub_entry)
                if sub_entry.isdigit() and int(sub_entry) in submission_ids and os.path.isdir(sub_path):
                    shutil.rmtree(sub_path)
