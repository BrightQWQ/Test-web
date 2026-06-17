"""Gemini 视频识别与后端上传检测测试。

本文件保留双模式入口：
- pytest 模式：`pytest tests/gemini-video/test_gemini_video.py`
  运行 `test_backend_detection_*` 系列单元测试，**不需要** Gemini API Key。
- 脚本模式：`python tests/gemini-video/test_gemini_video.py`
  直接调用真实 Gemini API（需要 GEMINI_API_KEY 与可选的视频路径参数）。
"""

import argparse
import base64
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from app.core.config import settings

GEMINI_API_KEY = settings.GEMINI_API_KEY
GEMINI_MODEL = settings.GEMINI_MODEL
UPLOAD_DIR = settings.UPLOAD_DIR

DEFAULT_VIDEO_PATH = str(Path(__file__).parent / "test_video.mp4")


# ── pytest 单元测试（不需要 API Key）─────────────────────────────

def test_url_to_path_round_trip(tmp_path):
    """url_to_path 应能解析 backend/.env UPLOAD_DIR 下的视频文件。"""
    from app.services.ai_service import url_to_path

    # 在 uploads/ 下创建一个临时文件模拟上传产物
    rel_dir = Path("uploads") / "video" / "pytest"
    abs_dir = Path(UPLOAD_DIR) / rel_dir
    abs_dir.mkdir(parents=True, exist_ok=True)
    abs_file = abs_dir / "sample.mp4"
    abs_file.write_bytes(b"\x00\x00\x00\x20ftypisom")

    try:
        url = f"/uploads/{rel_dir.as_posix()}/sample.mp4"
        local = url_to_path(url)
        assert local is not None
        assert os.path.normpath(local) == os.path.normpath(str(abs_file))
    finally:
        abs_file.unlink(missing_ok=True)


def test_url_to_base64_returns_data_uri(tmp_path):
    """url_to_base64 应返回 data: URI 形式。"""
    from app.services.ai_service import url_to_base64

    rel_dir = Path("uploads") / "video" / "pytest"
    abs_dir = Path(UPLOAD_DIR) / rel_dir
    abs_dir.mkdir(parents=True, exist_ok=True)
    abs_file = abs_dir / "b64.mp4"
    abs_file.write_bytes(b"\x00\x00\x00\x20ftypisom")

    try:
        url = f"/uploads/{rel_dir.as_posix()}/b64.mp4"
        b64 = url_to_base64(url)
        assert b64 is not None
        assert b64.startswith("data:video/mp4;base64,")
        # 内容应能解码回原始字节
        encoded = b64.split("base64,", 1)[1]
        assert base64.b64decode(encoded) == b"\x00\x00\x00\x20ftypisom"
    finally:
        abs_file.unlink(missing_ok=True)


@pytest.mark.skipif(
    not Path(DEFAULT_VIDEO_PATH).exists(),
    reason="缺少 test_video.mp4，跳过 FFmpeg 压缩测试",
)
def test_compress_video_for_gemini():
    """FFmpeg 压缩应产出更小的文件用于 Gemini token 优化。"""
    from app.utils.video import compress_video_for_gemini

    output_path = DEFAULT_VIDEO_PATH + ".compressed.mp4"
    if os.path.exists(output_path):
        os.remove(output_path)

    try:
        ok = compress_video_for_gemini(DEFAULT_VIDEO_PATH, output_path)
        assert ok, "压缩应返回 True"
        assert os.path.exists(output_path)
        # 压缩后通常更小（除非源视频已经很小）
        orig = os.path.getsize(DEFAULT_VIDEO_PATH)
        comp = os.path.getsize(output_path)
        assert comp < orig, f"压缩后应更小：{comp} vs {orig}"
    finally:
        if os.path.exists(output_path):
            os.remove(output_path)


# ── 脚本模式：直接调用真实 Gemini API（仅当作为 __main__ 运行时）──

def _get_ffmpeg_path() -> str | None:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        import shutil
        for cmd in ["ffmpeg", "ffmpeg.exe"]:
            path = shutil.which(cmd)
            if path:
                return path
        return None


def _compress_video(input_path: str, output_path: str) -> bool:
    ffmpeg = _get_ffmpeg_path()
    if not ffmpeg:
        print("[警告] 未找到 FFmpeg，跳过压缩")
        return False

    cmd = [
        ffmpeg, "-y", "-i", input_path,
        "-vf", "scale=-2:480,fps=2",
        "-c:v", "libx264", "-preset", "fast", "-crf", "28",
        "-c:a", "aac", "-b:a", "64k", "-ac", "1",
        "-movflags", "+faststart",
        output_path,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        return result.returncode == 0 and os.path.exists(output_path)
    except Exception:
        return False


def _upload_and_wait(client, file_path: str):
    uploaded = client.files.upload(file=file_path)
    waited = 0
    while uploaded.state == "PROCESSING" and waited < 120:
        time.sleep(2)
        waited += 2
        uploaded = client.files.get(name=uploaded.name)
    if uploaded.state == "FAILED":
        raise RuntimeError(f"文件处理失败: {uploaded.name}")
    return uploaded


def _run_real_gemini_test(video_path: str, prompt: str | None, model: str | None) -> None:
    if not GEMINI_API_KEY:
        print("[错误] GEMINI_API_KEY 未配置")
        sys.exit(1)
    if not os.path.exists(video_path):
        print(f"[错误] 视频文件不存在: {video_path}")
        sys.exit(1)

    try:
        from google import genai
    except ImportError:
        print("[错误] 未安装 google-genai")
        sys.exit(1)

    client = genai.Client(api_key=GEMINI_API_KEY)
    if not prompt:
        prompt = "详细描述这个视频的内容。"
    use_model = model or GEMINI_MODEL

    file_to_upload = video_path
    temp_file = None
    if video_path.endswith((".mp4", ".mov", ".avi", ".mkv", ".webm")):
        compressed = video_path + ".compressed.mp4"
        if _compress_video(video_path, compressed):
            file_to_upload = compressed
            temp_file = compressed

    try:
        uploaded = _upload_and_wait(client, file_to_upload)
        print(f"[调用] model={use_model}")
        response = client.models.generate_content(model=use_model, contents=[uploaded, prompt])
        print(response.text)
        print("[成功] 测试完成")
    finally:
        if temp_file and os.path.exists(temp_file):
            os.remove(temp_file)


def main():
    """脚本模式入口：用真实 Gemini API 测试视频识别。"""
    parser = argparse.ArgumentParser(description="Gemini API 视频识别测试（需要 API Key）")
    parser.add_argument("video", nargs="?", default=DEFAULT_VIDEO_PATH)
    parser.add_argument("prompt", nargs="?", default=None)
    parser.add_argument("--model", default=GEMINI_MODEL)
    args = parser.parse_args()
    _run_real_gemini_test(args.video, args.prompt, args.model)


if __name__ == "__main__":
    main()
