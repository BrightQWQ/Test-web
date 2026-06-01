"""测试 Gemini API 对视频文件的识别调用。

用法:
    python test_gemini_video.py [视频文件路径] [提示词]

默认使用脚本同目录下的 test_video.mp4，可直接运行：
    python test_gemini_video.py

示例:
    python test_gemini_video.py
    python test_gemini_video.py "D:\\videos\\sample.mp4"
    python test_gemini_video.py "D:\\videos\\sample.mp4" "描述视频中发生了什么"
    python test_gemini_video.py "D:\\videos\\sample.mp4" "提取视频中的所有文字"
"""

import argparse
import base64
import os
import subprocess
import sys
import time
from pathlib import Path

# 将 backend 加入路径以复用配置
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

# 先加载 backend/.env 到环境变量，再导入 settings
from dotenv import load_dotenv
load_dotenv(BACKEND_DIR / ".env")

from app.core.config import settings

GEMINI_API_KEY = settings.GEMINI_API_KEY
GEMINI_MODEL = settings.GEMINI_MODEL

# ============ 手动修改此处更改测试视频路径 ============
# 默认测试视频文件路径（位于本目录下，无需命令行传入）
DEFAULT_VIDEO_PATH = str(Path(__file__).parent / "test_video.mp4")
# ======================================================


def get_ffmpeg_path() -> str | None:
    """获取 FFmpeg 可执行文件路径。"""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        for cmd in ["ffmpeg", "ffmpeg.exe"]:
            import shutil
            path = shutil.which(cmd)
            if path:
                return path
        return None


def compress_video(input_path: str, output_path: str) -> bool:
    """用 FFmpeg 压缩视频，降低分辨率和帧率以减少 Gemini token。

    目标：480p 分辨率，2fps，单声道音频。
    """
    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
        print("[警告] 未找到 FFmpeg，跳过压缩")
        return False

    cmd = [
        ffmpeg,
        "-y",
        "-i", input_path,
        "-vf", "scale=-2:480,fps=2",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "28",
        "-c:a", "aac",
        "-b:a", "64k",
        "-ac", "1",
        "-movflags", "+faststart",
        output_path,
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            original_size = os.path.getsize(input_path)
            compressed_size = os.path.getsize(output_path)
            print(f"[压缩] {original_size / 1024 / 1024:.2f}MB -> {compressed_size / 1024 / 1024:.2f}MB")
            return True
        else:
            print(f"[错误] 压缩失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"[错误] 压缩异常: {e}")
        return False


def upload_and_wait(client, file_path: str):
    """上传文件并等待服务端处理完成。"""
    print(f"[上传] {file_path} ...")
    uploaded = client.files.upload(file=file_path)

    max_wait = 120
    waited = 0
    while uploaded.state == "PROCESSING" and waited < max_wait:
        time.sleep(2)
        waited += 2
        uploaded = client.files.get(name=uploaded.name)
        print(f"[等待] 处理中... {waited}s")

    if uploaded.state == "FAILED":
        raise RuntimeError(f"文件处理失败: {uploaded.name}")

    print(f"[完成] 文件已就绪: {uploaded.name}")
    return uploaded


def test_gemini_video(video_path: str, prompt: str | None = None, model: str | None = None):
    """测试 Gemini API 对视频文件的识别。"""
    if not GEMINI_API_KEY:
        print("[错误] GEMINI_API_KEY 未配置，请检查 backend/.env")
        sys.exit(1)

    if not os.path.exists(video_path):
        print(f"[错误] 视频文件不存在: {video_path}")
        sys.exit(1)

    try:
        from google import genai
    except ImportError:
        print("[错误] 未安装 google-genai，请运行: pip install google-genai")
        sys.exit(1)

    client = genai.Client(api_key=GEMINI_API_KEY)

    # 默认提示词
    if not prompt:
        prompt = "详细描述这个视频的内容，包括画面、动作、场景和任何可见的文字。"

    use_model = model or GEMINI_MODEL

    # 视频压缩
    temp_file = None
    file_to_upload = video_path

    if video_path.endswith((".mp4", ".mov", ".avi", ".mkv", ".webm")):
        compressed = video_path + ".compressed.mp4"
        if compress_video(video_path, compressed):
            file_to_upload = compressed
            temp_file = compressed

    try:
        # 上传视频
        uploaded_file = upload_and_wait(client, file_to_upload)

        # 调用 Gemini
        print(f"[调用] model={use_model}")
        print(f"[提示] {prompt}")
        print("-" * 40)

        response = client.models.generate_content(
            model=use_model,
            contents=[uploaded_file, prompt],
        )

        print(response.text)
        print("-" * 40)
        print("[成功] 测试完成")

    finally:
        # 清理临时文件
        if temp_file and os.path.exists(temp_file):
            os.remove(temp_file)
            print(f"[清理] 删除临时文件: {temp_file}")


def main():
    parser = argparse.ArgumentParser(description="测试 Gemini API 视频识别")
    parser.add_argument("video", nargs="?", default=DEFAULT_VIDEO_PATH, help=f"视频文件路径（默认: {DEFAULT_VIDEO_PATH}）")
    parser.add_argument("prompt", nargs="?", default=None, help="提示词（可选）")
    parser.add_argument("--model", default=GEMINI_MODEL, help=f"Gemini 模型（默认: {GEMINI_MODEL}）")

    args = parser.parse_args()

    test_gemini_video(args.video, args.prompt, args.model)


if __name__ == "__main__":
    main()
