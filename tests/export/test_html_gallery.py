"""HTML 画廊导出逻辑测试。

直接复用 backend/app/services/export_service.py 的真实 generate_html，
避免之前测试文件中重复粘贴辅助函数的问题。
"""

import os
import re
import tempfile
from datetime import datetime

from app.services.export_service import generate_html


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
        assert re.search(r"<article[^>]*card", content)
    finally:
        os.unlink(tmp_path)


def test_html_empty_video_editor_renders_dash():
    """空对象 {} 应被渲染为占位符，不能生成空 <video> 标签。"""
    html = generate_html(_make_submissions(), _make_template(), "http://localhost:5173")
    # 第二个提交的 field_4 是空对象，应该渲染为 "-"，而不是缺 src 的 <video>
    assert html.count("<video") == 1  # 只有第一个提交的视频
