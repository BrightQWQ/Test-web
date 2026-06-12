"""XLSX 导出逻辑测试。

本脚本独立运行，不依赖后端项目结构；待逻辑验证通过后，相关函数将迁移到
backend/app/services/export_service.py 中。
"""

import json
import os
import tempfile
from datetime import datetime
from io import BytesIO
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


def _absolute_url(url: str, base_url: str) -> str:
    if not url:
        return ""
    return url if url.startswith("http") else (base_url.rstrip("/") + "/" + url.lstrip("/"))


def _is_file_value(value: Any) -> bool:
    return isinstance(value, dict) and "url" in value and "type" in value


def _is_video_editor_value(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("video"), dict)
        and "url" in value["video"]
        and "type" in value["video"]
    )


def _is_lyria_value(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and not _is_file_value(value)
        and not _is_video_editor_value(value)
        and any(k in value for k in ("song_name", "model", "versions", "audio_url", "prompt"))
    )


def _is_ai_chat(value: Any) -> bool:
    if not isinstance(value, (list, dict)):
        return False
    items = value if isinstance(value, list) else [value]
    if not items:
        return False
    return all(
        isinstance(item, dict)
        and (("prompt" in item and "response" in item) or ("user" in item and "ai" in item))
        for item in items
    )


def build_schema_map(schema: list[dict]) -> dict[str, dict]:
    result = {}
    for item in schema:
        if not isinstance(item, dict):
            continue
        key = item.get("key") or item.get("id")
        if not key:
            continue
        result[key] = {
            "label": item.get("label", key),
            "type": item.get("type", "text"),
        }
    return result


def format_cell(value: Any, field_type: str, base_url: str) -> tuple[str, str | None]:
    if value is None:
        return "", None
    if isinstance(value, bool):
        return ("是" if value else "否"), None
    if isinstance(value, (int, float)):
        return str(value), None
    if isinstance(value, str):
        return value, None
    if isinstance(value, list):
        if _is_ai_chat(value):
            return f"{len(value)} 轮对话", None
        return ", ".join(str(v) for v in value), None
    if isinstance(value, dict):
        if value == {}:
            return "", None
        if _is_file_value(value):
            url = _absolute_url(value.get("url", ""), base_url)
            mime = value.get("type", "")
            if mime.startswith("video/"):
                return "点击查看视频", url
            if mime.startswith("audio/"):
                return "点击查看音频", url
            return "点击查看文件", url
        if _is_video_editor_value(value):
            url = _absolute_url(value["video"].get("url", ""), base_url)
            return "点击查看剪辑视频", url
        if _is_lyria_value(value):
            song = value.get("song_name", "未命名")
            versions = value.get("versions")
            suffix = f" ({len(versions)} 个版本)" if isinstance(versions, list) else ""
            return f"Lyria: {song}{suffix}", None
        if _is_ai_chat(value):
            return "1 轮对话", None
        return json.dumps(value, ensure_ascii=False), None
    return str(value), None


def _format_datetime(value: Any) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value or "")


def generate_xlsx(submissions: list[dict], template: dict, base_url: str) -> BytesIO:
    """根据提交数据和模板生成 XLSX 文件流。"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment

    schema = template.get("schema") or []
    schema_map = build_schema_map(schema)

    # 固定列 + 动态字段列（按 schema 顺序）
    fixed_headers = ["提交ID", "用户", "状态", "提交时间"]
    dynamic_keys = [item.get("key") or item.get("id") for item in schema if isinstance(item, dict) and (item.get("key") or item.get("id"))]
    dynamic_headers = [schema_map[k]["label"] for k in dynamic_keys]
    headers = fixed_headers + dynamic_headers

    wb = Workbook()
    ws = wb.active
    ws.title = "提交结果"

    # 表头样式
    header_font = Font(bold=True)
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row_idx, submission in enumerate(submissions, 2):
        data = submission.get("data", {})
        row_values = [
            submission.get("id"),
            submission.get("user_name") or submission.get("user_id"),
            submission.get("status"),
            _format_datetime(submission.get("created_at")),
        ]
        for key in dynamic_keys:
            value = data.get(key)
            field_type = schema_map.get(key, {}).get("type", "text")
            display, link = format_cell(value, field_type, base_url)
            row_values.append(display)
            # 超链接需要单独设置
            if link:
                ws.cell(row=row_idx, column=len(row_values)).hyperlink = link

        for col_idx, value in enumerate(row_values, 1):
            ws.cell(row=row_idx, column=col_idx, value=value)

    # 自动列宽
    for col_idx in range(1, len(headers) + 1):
        column_letter = get_column_letter(col_idx)
        max_length = 0
        for row in ws[column_letter]:
            try:
                length = len(str(row.value))
                if length > max_length:
                    max_length = length
            except Exception:
                pass
        ws.column_dimensions[column_letter].width = min(max(max_length + 2, 10), 50)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


# =================== 测试 ===================

def _make_template() -> dict:
    return {
        "schema": [
            {"id": "f1", "key": "field_1_prompt", "label": "Lyria 生成提示词", "type": "textarea"},
            {"id": "f2", "key": "field_2", "label": "综合评分(1-5)", "type": "rating"},
            {"id": "f3", "key": "field_4", "label": "剪辑输出视频", "type": "video_editor"},
            {"id": "f4", "key": "field_5", "label": "测试反馈", "type": "textarea"},
        ]
    }


def _make_submissions() -> list[dict]:
    return [
        {
            "id": 1,
            "user_name": "测试员 A",
            "status": "submitted",
            "created_at": datetime(2026, 6, 12, 14, 30),
            "data": {
                "field_1_prompt": "一段轻快的夏日音乐",
                "field_2": 4,
                "field_4": {
                    "video": {"url": "/uploads/results/video/default/1/edited.mp4", "type": "video/mp4"},
                    "segments": [{"start": 0, "end": 15}],
                },
                "field_5": "整体不错，但结尾略突兀",
            },
        },
        {
            "id": 2,
            "user_name": "测试员 B",
            "status": "submitted",
            "created_at": datetime(2026, 6, 12, 15, 10),
            "data": {
                "field_1_prompt": "悲伤钢琴曲",
                "field_2": 5,
                "field_4": {},
                "field_5": "",
            },
        },
    ]


def test_xlsx_headers_and_hyperlinks():
    buffer = generate_xlsx(_make_submissions(), _make_template(), "http://192.168.10.96:5173")
    assert buffer.getvalue()[:4] == b"PK\x03\x04"  # xlsx 是 zip 格式

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        tmp.write(buffer.getvalue())
        tmp_path = tmp.name

    try:
        wb = load_workbook(tmp_path)
        ws = wb.active
        headers = [cell.value for cell in ws[1]]
        assert headers == ["提交ID", "用户", "状态", "提交时间", "Lyria 生成提示词", "综合评分(1-5)", "剪辑输出视频", "测试反馈"]

        # 检查第一个提交的剪辑视频单元格是否有超链接
        video_cell = ws.cell(row=2, column=7)
        assert video_cell.value == "点击查看剪辑视频"
        assert video_cell.hyperlink is not None
        assert "edited.mp4" in video_cell.hyperlink.target

        # 检查评分单元格为数字字符串
        rating_cell = ws.cell(row=2, column=6)
        assert rating_cell.value == "4"
    finally:
        os.unlink(tmp_path)


def test_xlsx_empty_values():
    buffer = generate_xlsx(_make_submissions(), _make_template(), "http://localhost:5173")
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        tmp.write(buffer.getvalue())
        tmp_path = tmp.name
    try:
        wb = load_workbook(tmp_path)
        ws = wb.active
        # 第二个提交：video_editor 为空对象，应渲染为空字符串
        assert ws.cell(row=3, column=7).value in (None, "")
        # 第二个提交：feedback 为空字符串
        assert ws.cell(row=3, column=8).value in (None, "")
    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    test_xlsx_headers_and_hyperlinks()
    test_xlsx_empty_values()
    print("All XLSX generation tests passed.")
