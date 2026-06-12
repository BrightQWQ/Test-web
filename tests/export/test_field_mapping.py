"""字段映射与单元格格式化逻辑测试。

本脚本独立运行，不依赖后端项目结构；待逻辑验证通过后，相关函数将迁移到
backend/app/services/export_service.py 中。
"""

import json
from typing import Any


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


def _is_lyria_value(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and not _is_file_value(value)
        and not _is_video_editor_value(value)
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


# =================== 测试 ===================

def test_build_schema_map_normal():
    schema = [
        {"id": "f1", "key": "field_1_prompt", "label": "Lyria 生成提示词", "type": "textarea"},
        {"id": "f2", "key": "field_2", "label": "综合评分(1-5)", "type": "rating"},
    ]
    mapping = build_schema_map(schema)
    assert mapping["field_1_prompt"]["label"] == "Lyria 生成提示词"
    assert mapping["field_2"]["type"] == "rating"


def test_build_schema_map_fallback():
    schema = [
        {"id": "field_4", "type": "video_editor"},
        {"key": "field_5", "label": "无类型字段"},
    ]
    mapping = build_schema_map(schema)
    assert mapping["field_4"]["label"] == "field_4"
    assert mapping["field_5"]["type"] == "text"


def test_build_schema_map_ignores_invalid():
    schema = [
        None,
        {"label": "no key"},
        "not a dict",
        {"key": "valid", "label": "OK", "type": "text"},
    ]
    mapping = build_schema_map(schema)
    assert "valid" in mapping
    assert len(mapping) == 1


def test_format_cell_primitives():
    assert format_cell(None, "text", "http://localhost:5173") == ("", None)
    assert format_cell(True, "rating", "http://localhost:5173") == ("是", None)
    assert format_cell(False, "rating", "http://localhost:5173") == ("否", None)
    assert format_cell(5, "rating", "http://localhost:5173") == ("5", None)
    assert format_cell("hello", "text", "http://localhost:5173") == ("hello", None)


def test_format_cell_video_file():
    value = {"url": "/uploads/results/video/default/1/edited.mp4", "type": "video/mp4", "filename": "edited.mp4"}
    display, link = format_cell(value, "video", "http://192.168.10.96:5173")
    assert display == "点击查看视频"
    assert link == "http://192.168.10.96:5173/uploads/results/video/default/1/edited.mp4"


def test_format_cell_audio_file():
    value = {"url": "http://example.com/song.mp3", "type": "audio/mpeg"}
    display, link = format_cell(value, "audio", "http://localhost:5173")
    assert display == "点击查看音频"
    assert link == "http://example.com/song.mp3"


def test_format_cell_video_editor():
    value = {
        "video": {"url": "/uploads/results/video/default/2/final.mp4", "type": "video/mp4"},
        "segments": [{"start": 0, "end": 15}],
    }
    display, link = format_cell(value, "video_editor", "http://localhost:5173")
    assert display == "点击查看剪辑视频"
    assert link == "http://localhost:5173/uploads/results/video/default/2/final.mp4"


def test_format_cell_lyria():
    value = {"song_name": "夏日海风", "versions": [{"audio_url": "/1.mp3"}, {"audio_url": "/2.mp3"}]}
    display, link = format_cell(value, "lyria", "http://localhost:5173")
    assert display == "Lyria: 夏日海风 (2 个版本)"
    assert link is None


def test_format_cell_ai_chat():
    assert format_cell([{"prompt": "p1", "response": "r1"}, {"prompt": "p2", "response": "r2"}], "qwen", "") == (
        "2 轮对话",
        None,
    )
    assert format_cell({"user": "hi", "ai": "hello"}, "chat", "") == ("1 轮对话", None)


def test_format_cell_empty_object():
    assert format_cell({}, "text", "") == ("", None)


def test_format_cell_list_plain():
    assert format_cell(["a", "b", "c"], "select", "") == ("a, b, c", None)


if __name__ == "__main__":
    test_build_schema_map_normal()
    test_build_schema_map_fallback()
    test_build_schema_map_ignores_invalid()
    test_format_cell_primitives()
    test_format_cell_video_file()
    test_format_cell_audio_file()
    test_format_cell_video_editor()
    test_format_cell_lyria()
    test_format_cell_ai_chat()
    test_format_cell_empty_object()
    test_format_cell_list_plain()
    print("All field mapping tests passed.")
