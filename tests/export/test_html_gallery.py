"""HTML 画廊导出逻辑测试。

本脚本独立运行，不依赖后端项目结构；待逻辑验证通过后，相关函数将迁移到
backend/app/services/export_service.py 中。
"""

import json
import os
import re
import tempfile
from datetime import datetime
from typing import Any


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


def _format_datetime(value: Any) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value or "")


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
        if _is_file_value(value):
            url = _absolute_url(value.get("url", ""), base_url)
            mime = value.get("type", "")
            if mime.startswith("video/"):
                return f'<video controls src="{url}" style="max-width:100%;max-height:300px;"></video>'
            if mime.startswith("audio/"):
                return f'<audio controls src="{url}" style="width:100%;"></audio>'
            return f'<a href="{url}" target="_blank">查看文件</a>'
        if _is_video_editor_value(value):
            url = _absolute_url(value["video"].get("url", ""), base_url)
            return f'<video controls src="{url}" style="max-width:100%;max-height:300px;"></video>'
        if _is_lyria_value(value):
            song = value.get("song_name", "未命名")
            versions = value.get("versions", [])
            parts = [f"<strong>{song}</strong>"]
            if isinstance(versions, list):
                parts.append(f"({len(versions)} 个版本)")
                for idx, v in enumerate(versions, 1):
                    audio_url = v.get("audio_url") if isinstance(v, dict) else None
                    if audio_url:
                        parts.append(
                            f'版本 {idx}: <audio controls src="{_absolute_url(audio_url, base_url)}" style="width:100%;"></audio>'
                        )
            return "<br>".join(parts)
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        if not value:
            return "-"
        return "<br>".join(str(v) for v in value)
    return str(value)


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


def generate_html(submissions: list[dict], template: dict, base_url: str) -> str:
    """生成可离线浏览的 HTML 画廊报告。"""
    schema = template.get("schema") or []
    schema_map = build_schema_map(schema)
    dynamic_keys = [
        item.get("key") or item.get("id")
        for item in schema
        if isinstance(item, dict) and (item.get("key") or item.get("id"))
    ]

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
            <div class="field">
              <div class="field-label">{label}</div>
              <div class="field-value">{rendered}</div>
            </div>
            """

        cards.append(f"""
        <article class="card">
          <header>
            <div class="meta">
              <span>提交ID: {submission.get('id')}</span>
              <span>用户: {submission.get('user_name') or submission.get('user_id')}</span>
              <span>状态: {submission.get('status')}</span>
              <span>时间: {_format_datetime(submission.get('created_at'))}</span>
            </div>
          </header>
          <section class="fields">{fields_html}</section>
        </article>
        """)

    return f"""
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
      <meta charset="UTF-8">
      <title>{template.get('name', '测试结果报告')}</title>
      <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        h1 {{ text-align: center; color: #333; }}
        .container {{ max-width: 960px; margin: 0 auto; }}
        .card {{ background: #fff; border-radius: 12px; padding: 20px; margin-bottom: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
        .meta {{ display: flex; flex-wrap: wrap; gap: 16px; color: #666; font-size: 14px; margin-bottom: 16px; }}
        .fields {{ display: grid; gap: 16px; }}
        .field-label {{ font-weight: 600; color: #444; margin-bottom: 6px; }}
        .field-value {{ color: #333; line-height: 1.6; }}
        video, audio {{ display: block; margin-top: 8px; }}
      </style>
    </head>
    <body>
      <div class="container">
        <h1>{template.get('name', '测试结果报告')}</h1>
        {''.join(cards)}
      </div>
    </body>
    </html>
    """


# =================== 测试 ===================

def _make_template() -> dict:
    return {
        "name": "前置场景测试0602",
        "schema": [
            {"id": "f1", "key": "field_1_prompt", "label": "Lyria 生成提示词", "type": "textarea"},
            {"id": "f2", "key": "field_4", "label": "剪辑输出视频", "type": "video_editor"},
            {"id": "f3", "key": "field_2", "label": "综合评分(1-5)", "type": "rating"},
        ],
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
                "field_4": {
                    "video": {"url": "/uploads/results/video/default/1/edited.mp4", "type": "video/mp4"},
                },
                "field_2": 4,
            },
        },
        {
            "id": 2,
            "user_name": "测试员 B",
            "status": "submitted",
            "created_at": datetime(2026, 6, 12, 15, 10),
            "data": {
                "field_1_prompt": "悲伤钢琴曲",
                "field_4": {},
                "field_2": 5,
            },
        },
    ]


def test_html_contains_required_elements():
    html = generate_html(_make_submissions(), _make_template(), "http://192.168.10.96:5173")

    assert "<video" in html
    assert "</audio" not in html  # 本次 mock 没有音频字段
    assert "前置场景测试0602" in html
    assert "Lyria 生成提示词" in html
    assert "剪辑输出视频" in html
    assert "综合评分(1-5)" in html
    assert "测试员 A" in html
    assert "测试员 B" in html
    assert "edited.mp4" in html

    # 视频链接应为绝对 URL
    assert "http://192.168.10.96:5173/uploads/results/video/default/1/edited.mp4" in html


def test_html_writes_to_file():
    html = generate_html(_make_submissions(), _make_template(), "http://localhost:5173")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(html)
        tmp_path = tmp.name
    try:
        assert os.path.getsize(tmp_path) > 0
        with open(tmp_path, "r", encoding="utf-8") as f:
            content = f.read()
        assert re.search(r"<article class=\"card\">", content)
    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    test_html_contains_required_elements()
    test_html_writes_to_file()
    print("All HTML gallery tests passed.")
