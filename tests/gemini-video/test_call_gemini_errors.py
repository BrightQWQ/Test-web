"""call_gemini 错误处理与日志埋点测试。

完全 mock genai.Client，不调用真实 Gemini API。

覆盖场景：
1. URL 无法解析为本地文件 → 抛 FileNotFoundError
2. 上传 state 永远 PROCESSING → 抛 TimeoutError
3. 上传 state=FAILED → 抛 Exception
4. 正常路径 → 返回 response.text
5. 关键日志埋点（附件处理、压缩跳过、上传、调用）
"""

import logging
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# 复用 tests/conftest.py 的 sys.path 注入
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _make_local_video() -> str:
    """在 uploads/ 下造一个假视频文件，让 url_to_path 能解析成功。"""
    from app.core.config import settings

    upload_dir = Path(settings.UPLOAD_DIR) / "uploads" / "video" / "test_call_gemini"
    upload_dir.mkdir(parents=True, exist_ok=True)
    fake = upload_dir / "sample.mp4"
    fake.write_bytes(b"\x00\x00\x00\x20ftypisom")
    return f"/uploads/uploads/video/test_call_gemini/sample.mp4"


def _cleanup_local_video() -> None:
    from app.core.config import settings

    upload_dir = Path(settings.UPLOAD_DIR) / "uploads" / "video" / "test_call_gemini"
    if upload_dir.exists():
        for f in upload_dir.iterdir():
            f.unlink(missing_ok=True)
        upload_dir.rmdir()


class _FakeUploadedFile:
    """模拟 google-genai 上传返回的 File 对象。"""

    def __init__(self, name: str = "fake-file", state_sequence=None):
        self.name = name
        # state_sequence 允许模拟每次 get 返回不同 state
        self._states = state_sequence or ["ACTIVE"]
        self._idx = 0

    @property
    def state(self):
        if self._idx >= len(self._states):
            return self._states[-1]
        return self._states[self._idx]

    def next_state(self):
        self._idx += 1


def _build_mock_client(uploaded: _FakeUploadedFile) -> MagicMock:
    """构造一个 mock genai.Client，上传固定返回 uploaded。"""
    client = MagicMock()
    client.files.upload.return_value = uploaded
    client.files.get.side_effect = lambda name: (uploaded.next_state() or uploaded)
    client.models.generate_content.return_value = MagicMock(text="ok")
    return client


# ──────────── 测试用例 ────────────


def test_url_parse_failure_raises_filenotfound():
    """URL 无法解析为本地文件时应抛 FileNotFoundError，而不是把 URL 当文本塞进 prompt。"""
    from app.services.ai_service import call_gemini

    fake_client = _build_mock_client(_FakeUploadedFile())
    with patch("google.genai.Client", return_value=fake_client):
        with pytest.raises(FileNotFoundError, match="附件无法解析"):
            call_gemini(
                prompt="test",
                attachments=[{"url": "http://example.com/nonexistent.mp4", "type": "video/mp4"}],
            )


def test_upload_processing_forever_raises_timeout(monkeypatch):
    """上传 state 一直 PROCESSING 超过 max_wait 时应抛 TimeoutError。"""
    from app.services.ai_service import call_gemini
    import time as time_mod

    # 把 time.sleep 替换成 no-op，避免测试卡 120s
    monkeypatch.setattr(time_mod, "sleep", lambda *_: None)

    url = _make_local_video()
    try:
        # 永远返回 PROCESSING
        forever_processing = _FakeUploadedFile(state_sequence=["PROCESSING"] * 1000)
        fake_client = _build_mock_client(forever_processing)

        with patch("google.genai.Client", return_value=fake_client):
            with pytest.raises(TimeoutError, match="文件处理超时"):
                call_gemini(
                    prompt="test",
                    attachments=[{"url": url, "type": "video/mp4"}],
                )
    finally:
        _cleanup_local_video()


def test_upload_failed_state_raises_exception():
    """上传 state=FAILED 时应抛异常并带 file name。"""
    from app.services.ai_service import call_gemini

    url = _make_local_video()
    try:
        failed = _FakeUploadedFile(state_sequence=["FAILED"])
        fake_client = _build_mock_client(failed)

        with patch("google.genai.Client", return_value=fake_client):
            with pytest.raises(Exception, match="File processing failed"):
                call_gemini(
                    prompt="test",
                    attachments=[{"url": url, "type": "video/mp4"}],
                )
    finally:
        _cleanup_local_video()


def test_successful_call_returns_response_text():
    """正常流程返回 response.text。"""
    from app.services.ai_service import call_gemini

    url = _make_local_video()
    try:
        active = _FakeUploadedFile(state_sequence=["ACTIVE"])
        fake_client = _build_mock_client(active)
        fake_client.models.generate_content.return_value = MagicMock(text="hello world")

        with patch("google.genai.Client", return_value=fake_client):
            result = call_gemini(prompt="hi", attachments=[{"url": url, "type": "video/mp4"}])
            assert result == "hello world"
    finally:
        _cleanup_local_video()


def test_logging_emits_attachment_and_upload_events(caplog):
    """正常流程应输出关键日志：附件处理、上传、调用、耗时。"""
    from app.services.ai_service import call_gemini

    url = _make_local_video()
    try:
        active = _FakeUploadedFile(state_sequence=["ACTIVE"])
        fake_client = _build_mock_client(active)

        with caplog.at_level(logging.INFO, logger="ai_service"):
            with patch("google.genai.Client", return_value=fake_client):
                call_gemini(prompt="hi", attachments=[{"url": url, "type": "video/mp4"}])

        # 至少应出现这些关键日志片段
        messages = " ".join(r.message for r in caplog.records)
        assert "附件" in messages or "处理" in messages, f"缺少附件处理日志: {messages}"
        assert "上传" in messages or "upload" in messages.lower(), f"缺少上传日志: {messages}"
    finally:
        _cleanup_local_video()


def test_missing_type_does_not_crash():
    """附件缺少 type 字段时不应崩溃（当前会走 client.files.upload 默认 mime）。"""
    from app.services.ai_service import call_gemini

    url = _make_local_video()
    try:
        active = _FakeUploadedFile(state_sequence=["ACTIVE"])
        fake_client = _build_mock_client(active)

        with patch("google.genai.Client", return_value=fake_client):
            result = call_gemini(prompt="hi", attachments=[{"url": url}])
            assert result == "ok"
    finally:
        _cleanup_local_video()


# ──────────── system_instruction 与重试机制 ────────────


def test_system_prompt_passed_via_system_instruction():
    """system_prompt 应通过 GenerateContentConfig.system_instruction 传递，而不是塞进 contents。"""
    from app.services.ai_service import call_gemini

    fake_client = _build_mock_client(_FakeUploadedFile())
    sys_prompt = "你是严谨的视频内容分析师"

    with patch("google.genai.Client", return_value=fake_client):
        call_gemini(prompt="分析视频", system_prompt=sys_prompt)

    # 检查 generate_content 调用参数
    call_kwargs = fake_client.models.generate_content.call_args.kwargs
    assert "config" in call_kwargs

    # system_instruction 应等于 sys_prompt
    config = call_kwargs["config"]
    si = getattr(config, "system_instruction", None)
    assert si == sys_prompt, (
        f"system_instruction 应等于 sys_prompt，实际: {si!r}"
    )

    # contents 不应包含 system_prompt 字符串（应只包含 uploaded file 和用户 prompt）
    contents = call_kwargs.get("contents", [])
    for part in contents:
        assert part != sys_prompt, "system_prompt 不应出现在 contents 里"


def test_failed_state_triggers_retry():
    """上传 state=FAILED 时应重试，3 次全 FAILED 才抛异常。"""
    from app.services.ai_service import call_gemini

    url = _make_local_video()
    try:
        # 每次 upload 返回新的 FAILED file（模拟重新上传拿新 file name）
        fake_client = MagicMock()
        fake_client.files.upload.side_effect = [
            MagicMock(state="FAILED", name="attempt1"),
            MagicMock(state="FAILED", name="attempt2"),
            MagicMock(state="FAILED", name="attempt3"),
        ]
        fake_client.models.generate_content.return_value = MagicMock(text="ok")

        with patch("google.genai.Client", return_value=fake_client):
            with pytest.raises(Exception, match="File processing failed"):
                call_gemini(
                    prompt="test",
                    attachments=[{"url": url, "type": "video/mp4"}],
                )

        assert fake_client.files.upload.call_count == 3, (
            f"FAILED 应重试到 3 次，实际 {fake_client.files.upload.call_count}"
        )
    finally:
        _cleanup_local_video()


def test_failed_then_active_recovers(monkeypatch):
    """第一次 FAILED，重试后 ACTIVE，应成功返回。"""
    import time as time_mod
    monkeypatch.setattr(time_mod, "sleep", lambda *_: None)

    from app.services.ai_service import call_gemini

    url = _make_local_video()
    try:
        fake_client = MagicMock()
        fake_client.files.upload.side_effect = [
            MagicMock(state="FAILED", name="attempt1"),
            MagicMock(state="ACTIVE", name="attempt2"),
        ]
        fake_client.models.generate_content.return_value = MagicMock(text="recovered")

        with patch("google.genai.Client", return_value=fake_client):
            result = call_gemini(prompt="test", attachments=[{"url": url, "type": "video/mp4"}])

        assert result == "recovered"
        assert fake_client.files.upload.call_count == 2, "应重试 1 次"
    finally:
        _cleanup_local_video()
