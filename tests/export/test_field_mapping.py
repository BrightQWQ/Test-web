"""字段映射与单元格格式化逻辑测试。

直接复用 backend/app/services/export_service.py 的真实函数，
避免之前测试文件中重复粘贴导致的"测试假逻辑"问题。
"""

from app.services.export_service import (
    build_schema_map,
    format_cell,
    is_ai_chat,
    is_file_value,
    is_lyria_value,
    is_video_editor_value,
)


BASE_URL = "http://localhost:5173"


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
    assert format_cell(None, "text", BASE_URL) == ("", None)
    assert format_cell(True, "rating", BASE_URL) == ("是", None)
    assert format_cell(False, "rating", BASE_URL) == ("否", None)
    assert format_cell(5, "rating", BASE_URL) == ("5", None)
    assert format_cell("hello", "text", BASE_URL) == ("hello", None)


def test_format_cell_video_file():
    value = {"url": "/uploads/results/video/default/1/edited.mp4", "type": "video/mp4", "filename": "edited.mp4"}
    display, link = format_cell(value, "video", "http://192.168.10.96:5173")
    assert display == "点击查看视频"
    assert link == "http://192.168.10.96:5173/uploads/results/video/default/1/edited.mp4"


def test_format_cell_audio_file():
    value = {"url": "http://example.com/song.mp3", "type": "audio/mpeg"}
    display, link = format_cell(value, "audio", BASE_URL)
    assert display == "点击查看音频"
    assert link == "http://example.com/song.mp3"


def test_format_cell_video_editor():
    value = {
        "video": {"url": "/uploads/results/video/default/2/final.mp4", "type": "video/mp4"},
        "segments": [{"start": 0, "end": 15}],
    }
    display, link = format_cell(value, "video_editor", BASE_URL)
    assert display == "点击查看剪辑视频"
    assert link == "http://localhost:5173/uploads/results/video/default/2/final.mp4"


def test_format_cell_lyria():
    value = {"song_name": "夏日海风", "versions": [{"audio_url": "/1.mp3"}, {"audio_url": "/2.mp3"}]}
    display, link = format_cell(value, "lyria", BASE_URL)
    assert display == "Lyria: 夏日海风 (2 个版本)"
    assert link is None


def test_format_cell_ai_chat():
    assert format_cell(
        [{"prompt": "p1", "response": "r1"}, {"prompt": "p2", "response": "r2"}],
        "qwen",
        "",
    ) == ("2 轮对话", None)
    assert format_cell({"user": "hi", "ai": "hello"}, "chat", "") == ("1 轮对话", None)


def test_format_cell_empty_object():
    assert format_cell({}, "text", "") == ("", None)


def test_format_cell_list_plain():
    assert format_cell(["a", "b", "c"], "select", "") == ("a, b, c", None)


def test_guard_functions():
    """辅助类型守卫函数应能正确区分文件/视频剪辑/lyria/对话。"""
    assert is_file_value({"url": "/x", "type": "video/mp4"})
    assert not is_file_value({"url": "/x"})  # 缺 type
    assert is_video_editor_value({"video": {"url": "/x", "type": "video/mp4"}})
    assert is_lyria_value({"song_name": "x", "versions": []})
    assert is_ai_chat([{"prompt": "p", "response": "r"}])
    assert is_ai_chat([{"user": "u", "ai": "a"}])
