"""导出服务：将提交数据转换为可读的 XLSX 与 HTML 报告。"""

import json
from datetime import datetime
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


METADATA_HEADERS = ["提交ID", "用户", "状态", "提交时间"]


def build_schema_map(schema: list[dict]) -> dict[str, dict]:
    """由模板 schema 建立字段 key -> {label, type} 映射。"""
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


def absolute_url(url: str, base_url: str) -> str:
    """相对 URL 转为绝对 URL。"""
    if not url:
        return ""
    return url if url.startswith("http") else (base_url.rstrip("/") + "/" + url.lstrip("/"))


def is_file_value(value: Any) -> bool:
    return isinstance(value, dict) and "url" in value and "type" in value


def is_video_editor_value(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("video"), dict)
        and "url" in value["video"]
        and "type" in value["video"]
    )


def is_ai_chat(value: Any) -> bool:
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


def is_lyria_value(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and not is_file_value(value)
        and not is_video_editor_value(value)
        and any(k in value for k in ("song_name", "model", "versions", "audio_url", "prompt"))
    )


def format_cell(value: Any, field_type: str, base_url: str) -> tuple[str, str | None]:
    """将字段值格式化为 (显示文本, 超链接URL)。"""
    if value is None:
        return "", None
    if isinstance(value, bool):
        return ("是" if value else "否"), None
    if isinstance(value, (int, float)):
        return str(value), None
    if isinstance(value, str):
        return value, None
    if isinstance(value, list):
        if is_ai_chat(value):
            return f"{len(value)} 轮对话", None
        return ", ".join(str(v) for v in value), None
    if isinstance(value, dict):
        if value == {}:
            return "", None
        if is_file_value(value):
            url = absolute_url(value.get("url", ""), base_url)
            mime = value.get("type", "")
            if mime.startswith("video/"):
                return "点击查看视频", url
            if mime.startswith("audio/"):
                return "点击查看音频", url
            return "点击查看文件", url
        if is_video_editor_value(value):
            url = absolute_url(value["video"].get("url", ""), base_url)
            return "点击查看剪辑视频", url
        if is_lyria_value(value):
            song = value.get("song_name", "未命名")
            versions = value.get("versions")
            suffix = f" ({len(versions)} 个版本)" if isinstance(versions, list) else ""
            return f"Lyria: {song}{suffix}", None
        if is_ai_chat(value):
            return "1 轮对话", None
        return json.dumps(value, ensure_ascii=False), None
    return str(value), None


def format_datetime(value: Any) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value or "")


def _collect_dynamic_keys(schema: list[dict]) -> list[str]:
    return [
        item.get("key") or item.get("id")
        for item in schema
        if isinstance(item, dict) and (item.get("key") or item.get("id"))
    ]


def generate_xlsx(submissions: list[dict], template: dict, base_url: str) -> BytesIO:
    """根据提交数据和模板生成 XLSX 文件流。"""
    schema = template.get("schema") or []
    schema_map = build_schema_map(schema)
    dynamic_keys = _collect_dynamic_keys(schema)

    fixed_headers = METADATA_HEADERS
    dynamic_headers = [schema_map[k]["label"] for k in dynamic_keys]
    headers = fixed_headers + dynamic_headers

    wb = Workbook()
    ws = wb.active
    ws.title = "提交结果"

    header_font = Font(bold=True)
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row_idx, submission in enumerate(submissions, 2):
        data = submission.get("data", {})
        row_values: list[Any] = [
            submission.get("id"),
            submission.get("user_name") or submission.get("user_id"),
            submission.get("status"),
            format_datetime(submission.get("created_at")),
        ]
        hyperlinks: dict[int, str] = {}

        for key in dynamic_keys:
            value = data.get(key)
            field_type = schema_map.get(key, {}).get("type", "text")
            display, link = format_cell(value, field_type, base_url)
            row_values.append(display)
            if link:
                hyperlinks[len(row_values)] = link

        for col_idx, value in enumerate(row_values, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            if col_idx in hyperlinks:
                cell.hyperlink = hyperlinks[col_idx]

    # 自动列宽
    for col_idx in range(1, len(headers) + 1):
        column_letter = get_column_letter(col_idx)
        max_length = 0
        for cell in ws[column_letter]:
            try:
                length = len(str(cell.value))
                if length > max_length:
                    max_length = length
            except Exception:
                pass
        ws.column_dimensions[column_letter].width = min(max(max_length + 2, 10), 50)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def _format_value_for_html(value: Any, field_type: str, base_url: str) -> str:
    """把字段值渲染为 HTML 片段。"""
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "是" if value else "否"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return value.replace("\n", "<br>") or "-"
    if isinstance(value, dict):
        if value == {}:
            return "-"
        if is_file_value(value):
            url = absolute_url(value.get("url", ""), base_url)
            mime = value.get("type", "")
            if mime.startswith("video/"):
                return f'<video controls src="{url}" style="max-width:100%;max-height:300px;"></video>'
            if mime.startswith("audio/"):
                return f'<audio controls src="{url}" style="width:100%;"></audio>'
            return f'<a href="{url}" target="_blank">查看文件</a>'
        if is_video_editor_value(value):
            url = absolute_url(value["video"].get("url", ""), base_url)
            return f'<video controls src="{url}" style="max-width:100%;max-height:300px;"></video>'
        if is_lyria_value(value):
            song = value.get("song_name", "未命名")
            versions = value.get("versions", [])
            parts = [f"<strong>{song}</strong>"]
            if isinstance(versions, list):
                parts.append(f"({len(versions)} 个版本)")
                for idx, v in enumerate(versions, 1):
                    audio_url = v.get("audio_url") if isinstance(v, dict) else None
                    if audio_url:
                        parts.append(
                            f'版本 {idx}: <audio controls src="{absolute_url(audio_url, base_url)}" style="width:100%;"></audio>'
                        )
            return "<br>".join(parts)
        if is_ai_chat(value):
            return "1 轮对话"
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        if not value:
            return "-"
        return "<br>".join(str(v) for v in value)
    return str(value)


def generate_html(submissions: list[dict], template: dict, base_url: str) -> str:
    """生成可离线浏览的 HTML 画廊报告。"""
    schema = template.get("schema") or []
    schema_map = build_schema_map(schema)
    dynamic_keys = _collect_dynamic_keys(schema)

    cards = []
    for submission in submissions:
        data = submission.get("data", {})
        fields_html = ""
        for key in dynamic_keys:
            label = schema_map.get(key, {}).get("label", key)
            field_type = schema_map.get(key, {}).get("type", "text")
            value = data.get(key)
            rendered = _format_value_for_html(value, field_type, base_url)
            fields_html += f"""
            <div class="field" style="margin-bottom:16px;">
              <div class="field-label" style="font-weight:600;color:#444;margin-bottom:6px;">{label}</div>
              <div class="field-value" style="color:#333;line-height:1.6;">{rendered}</div>
            </div>
            """

        cards.append(f"""
        <article class="card" style="background:#fff;border-radius:12px;padding:20px;margin-bottom:24px;box-shadow:0 2px 8px rgba(0,0,0,0.06);">
          <header style="margin-bottom:16px;">
            <div class="meta" style="display:flex;flex-wrap:wrap;gap:16px;color:#666;font-size:14px;">
              <span>提交ID: {submission.get('id')}</span>
              <span>用户: {submission.get('user_name') or submission.get('user_id')}</span>
              <span>状态: {submission.get('status')}</span>
              <span>时间: {format_datetime(submission.get('created_at'))}</span>
            </div>
          </header>
          <section class="fields">{fields_html}</section>
        </article>
        """)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>{template.get('name', '测试结果报告')}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
    h1 {{ text-align: center; color: #333; }}
    .container {{ max-width: 960px; margin: 0 auto; }}
    video, audio {{ display: block; margin-top: 8px; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>{template.get('name', '测试结果报告')}</h1>
    {''.join(cards)}
  </div>
</body>
</html>"""
