"""端到端测试：验证前端上传 → 后端 AI Service 视频检测完整链路。

依赖 conftest.py 已加入 backend 到 sys.path，可直接 import app.xxx。
不依赖真实 Gemini API Key，只验证后端处理逻辑（url_to_path / url_to_base64 /
compress_video_for_gemini）。
"""

import os
import uuid

import pytest

from app.core.config import settings
from app.services.ai_service import url_to_path, url_to_base64
from app.utils.video import compress_video_for_gemini


UPLOAD_DIR = settings.UPLOAD_DIR


def simulate_upload_return_url(media_type: str, user_id: int, filename: str) -> str:
    """模拟 upload.py 返回的 URL 格式（与生产代码保持协议一致）。"""
    return f"/uploads/uploads/{media_type}/{user_id}/{filename}"


def simulate_frontend_fullurl(url: str, origin: str = "http://localhost:5173") -> str:
    """模拟前端 useAIChat.ts 中 fullUrl() 的逻辑。"""
    if url.startswith("http"):
        return url
    return origin + url


def test_url_format_consistency():
    """前后端 URL 格式应一致，url_to_path 能正确反解。"""
    test_dir = os.path.join(UPLOAD_DIR, "uploads", "video", "1")
    os.makedirs(test_dir, exist_ok=True)
    test_file = os.path.join(test_dir, "test.mp4")
    with open(test_file, "wb") as f:
        f.write(b"\x00\x00\x00\x20ftypisom")

    try:
        upload_url = simulate_upload_return_url("video", 1, "test.mp4")
        full_url = simulate_frontend_fullurl(upload_url)

        local_path = url_to_path(full_url)
        expected_path = os.path.normpath(os.path.join(UPLOAD_DIR, "uploads", "video", "1", "test.mp4"))
        assert local_path is not None
        assert os.path.normpath(local_path) == expected_path

        # 直接传入相对 URL 也应解析
        local_path2 = url_to_path(upload_url)
        assert os.path.normpath(local_path2) == expected_path
    finally:
        if os.path.exists(test_file):
            os.remove(test_file)


@pytest.mark.skipif(
    not os.path.exists(os.path.join(os.path.dirname(__file__), "test_video.mp4")),
    reason="缺少 test_video.mp4 真实视频，跳过完整链路测试",
)
def test_real_file_detection():
    """使用真实视频文件测试 url_to_path / url_to_base64 / FFmpeg 压缩全链路。"""
    TEST_VIDEO = os.path.join(os.path.dirname(__file__), "test_video.mp4")

    media_type = "video"
    user_id = 999
    filename = f"test_{uuid.uuid4().hex[:8]}.mp4"
    target_dir = os.path.join(UPLOAD_DIR, "uploads", media_type, str(user_id))
    os.makedirs(target_dir, exist_ok=True)
    target_path = os.path.join(target_dir, filename)

    import shutil
    shutil.copy2(TEST_VIDEO, target_path)

    try:
        upload_url = simulate_upload_return_url(media_type, user_id, filename)
        full_url = simulate_frontend_fullurl(upload_url)

        local_path = url_to_path(full_url)
        assert local_path is not None
        assert os.path.exists(local_path)

        b64 = url_to_base64(full_url)
        assert b64 is not None
        assert b64.startswith("data:video/mp4;base64,")

        compressed_path = local_path + ".compressed.mp4"
        try:
            ok = compress_video_for_gemini(local_path, compressed_path)
            assert ok and os.path.exists(compressed_path)
        finally:
            if os.path.exists(compressed_path):
                os.remove(compressed_path)
    finally:
        if os.path.exists(target_path):
            os.remove(target_path)


def test_url_to_path_returns_none_for_missing_file():
    fake = "http://localhost:5173/uploads/uploads/video/999/nonexistent.mp4"
    assert url_to_path(fake) is None


def test_url_to_path_returns_none_for_external_url():
    external = "https://example.com/video.mp4"
    assert url_to_path(external) is None


def test_url_to_path_handles_image(tmp_path):
    """图片 URL 也应能被解析（前端会上传图片附件给 Qwen）。"""
    img_dir = os.path.join(UPLOAD_DIR, "uploads", "image", "1")
    os.makedirs(img_dir, exist_ok=True)
    img_file = os.path.join(img_dir, "test.jpg")
    with open(img_file, "wb") as f:
        f.write(b"\xff\xd8\xff\xe0\x00\x10JFIF")

    try:
        img_url = "/uploads/uploads/image/1/test.jpg"
        img_path = url_to_path(img_url)
        assert img_path is not None
        assert os.path.exists(img_path)
    finally:
        if os.path.exists(img_file):
            os.remove(img_file)
