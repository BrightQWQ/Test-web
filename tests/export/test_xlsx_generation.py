"""XLSX 导出逻辑测试。

直接复用 backend/app/services/export_service.py 的真实 generate_xlsx，
避免之前测试文件中重复粘贴辅助函数的问题。
"""

import os
import tempfile
from datetime import datetime

from openpyxl import load_workbook

from app.services.export_service import generate_xlsx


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


def _save_to_tmp(buffer) -> str:
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        tmp.write(buffer.getvalue())
        return tmp.name


def test_xlsx_headers_and_hyperlinks():
    buffer = generate_xlsx(_make_submissions(), _make_template(), "http://192.168.10.96:5173")
    assert buffer.getvalue()[:4] == b"PK\x03\x04"  # xlsx 是 zip 格式

    tmp_path = _save_to_tmp(buffer)
    try:
        wb = load_workbook(tmp_path)
        ws = wb.active
        headers = [cell.value for cell in ws[1]]
        assert headers == [
            "提交ID", "用户", "状态", "提交时间",
            "Lyria 生成提示词", "综合评分(1-5)", "剪辑输出视频", "测试反馈",
        ]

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
    tmp_path = _save_to_tmp(buffer)
    try:
        wb = load_workbook(tmp_path)
        ws = wb.active
        # 第二个提交：video_editor 为空对象，应渲染为空字符串
        assert ws.cell(row=3, column=7).value in (None, "")
        # 第二个提交：feedback 为空字符串
        assert ws.cell(row=3, column=8).value in (None, "")
    finally:
        os.unlink(tmp_path)
