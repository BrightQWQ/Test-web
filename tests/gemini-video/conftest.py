"""gemini-video 测试夹具。"""

from pathlib import Path

import pytest

from app.services.ai_service import _jobs


TEST_DIR = Path(__file__).resolve().parent
TEST_VIDEO = TEST_DIR / "test_video.mp4"


@pytest.fixture(autouse=True)
def clear_jobs():
    """每个测试开始前清空内存 jobs 字典，避免相互影响。"""
    _jobs.clear()
    yield
    _jobs.clear()
