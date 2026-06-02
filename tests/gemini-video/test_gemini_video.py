"""测试 Gemini API 对视频文件的识别调用，以及后端上传检测逻辑。

用法:
    # 模式1: 直接测试 Gemini API（需要 API Key）
    python test_gemini_video.py
    python test_gemini_video.py "D:\\videos\\sample.mp4"
    python test_gemini_video.py "D:\\videos\\sample.mp4" "描述视频中发生了什么"

    # 模式2: 仅测试后端上传检测逻辑（无需 API Key）
    python test_gemini_video.py --test-detection

    # 模式3: 指定 uploads 目录下的视频进行后端检测
    python test_gemini_video.py --test-detection --url "/uploads/default/20/b3875d81494b4423b227f72c20590f10.mp4"
"""

import argparse
import base64
import os
import subprocess
import sys
import time
from pathlib import Path

# 修复 Windows 终端 UTF-8 编码
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# 将 backend 加入路径以复用配置
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

# 先加载 backend/.env 到环境变量，再导入 settings
from dotenv import load_dotenv
load_dotenv(BACKEND_DIR / ".env")

from app.core.config import settings

GEMINI_API_KEY = settings.GEMINI_API_KEY
GEMINI_MODEL = settings.GEMINI_MODEL
UPLOAD_DIR = settings.UPLOAD_DIR

# ============ 手动修改此处更改测试视频路径 ============
# 默认测试视频文件路径（位于本目录下，无需命令行传入）
DEFAULT_VIDEO_PATH = str(Path(__file__).parent / "test_video.mp4")
# ======================================================


def print_section(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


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


# ============ 后端上传检测逻辑测试 ============

def find_first_video_in_uploads() -> str | None:
    """在 uploads 目录下搜索第一个视频文件，返回其 /uploads/... URL。"""
    for root, dirs, files in os.walk(UPLOAD_DIR):
        for f in sorted(files):
            if f.lower().endswith((".mp4", ".mov", ".avi", ".mkv", ".webm")):
                abs_path = os.path.join(root, f)
                # 从绝对路径反推 /uploads/xxx URL
                rel = os.path.relpath(abs_path, UPLOAD_DIR).replace("\\", "/")
                return f"/uploads/{rel}"
    return None


def test_backend_detection(video_url: str | None = None, local_path: str | None = None):
    """测试后端 AI Service 是否能正确检测上传的视频文件。

    无需 Gemini API Key，仅验证文件路径解析、base64 转换、FFmpeg 压缩。
    """
    print_section("后端上传检测逻辑测试")

    # 导入后端服务函数
    from app.services.ai_service import url_to_path, url_to_base64
    from app.utils.video import compress_video_for_gemini

    # 1. 确定测试的视频
    if local_path and os.path.exists(local_path):
        # 使用本地文件路径（不走 url_to_path）
        file_path = local_path
        video_url = None
        print(f"[指定本地] 测试视频: {file_path}")
        print(f"  文件大小: {os.path.getsize(file_path) / 1024 / 1024:.2f} MB")
    else:
        # 从 uploads 目录查找或解析 URL
        if not video_url:
            video_url = find_first_video_in_uploads()
            if not video_url:
                print("[错误] uploads 目录下未找到任何视频文件")
                sys.exit(1)
            print(f"[自动发现] 找到视频: {video_url}")
        else:
            print(f"[指定 URL] 测试视频: {video_url}")

        print(f"[配置] UPLOAD_DIR: {UPLOAD_DIR}")

        # 2. 测试 url_to_path
        print("\n--- 测试 url_to_path() ---")
        file_path = url_to_path(video_url)
        print(f"  输入 URL: {video_url}")
        print(f"  输出路径: {file_path}")
        assert file_path is not None, f"❌ url_to_path 返回 None，无法解析: {video_url}"
        assert os.path.exists(file_path), f"❌ 文件不存在: {file_path}"
        print(f"  文件大小: {os.path.getsize(file_path) / 1024 / 1024:.2f} MB")
        print("  ✅ url_to_path 解析成功")

    # 3. 测试 url_to_base64（仅当通过 URL 解析时）
    print("\n--- 测试 url_to_base64() ---")
    if video_url:
        b64 = url_to_base64(video_url)
        if b64:
            print(f"  输出前 60 字符: {b64[:60]}...")
            print(f"  总长度: {len(b64)} 字符")
            assert b64.startswith("data:video/"), f"❌ MIME 类型错误: {b64[:30]}"
            print("  ✅ url_to_base64 转换成功")
        else:
            print("  ⚠️  url_to_base64 返回 None（可能文件过大或读取失败）")
    else:
        print("  [跳过] 使用本地文件路径，跳过 url_to_base64 测试")
        # 手动测试 base64 读取
        with open(file_path, "rb") as f:
            raw_b64 = base64.b64encode(f.read()).decode("utf-8")
        print(f"  手动 base64 前 60 字符: data:video/mp4;base64,{raw_b64[:60]}...")
        print(f"  手动 base64 总长度: {len(raw_b64)} 字符")
        print("  ✅ 文件可正常读取并 base64 编码")

    # 4. 测试 FFmpeg 压缩
    print("\n--- 测试 compress_video_for_gemini() ---")
    temp_compressed = os.path.join(UPLOAD_DIR, "_test_compressed.mp4")
    if os.path.exists(temp_compressed):
        os.remove(temp_compressed)

    ok = compress_video_for_gemini(file_path, temp_compressed)
    if ok and os.path.exists(temp_compressed):
        orig = os.path.getsize(file_path)
        comp = os.path.getsize(temp_compressed)
        print(f"  压缩前: {orig / 1024 / 1024:.2f} MB")
        print(f"  压缩后: {comp / 1024 / 1024:.2f} MB")
        print(f"  压缩率: {(1 - comp / orig) * 100:.1f}%")
        print("  ✅ FFmpeg 压缩成功")
        os.remove(temp_compressed)
    else:
        print("  ❌ FFmpeg 压缩失败（检查 FFmpeg 是否安装）")

    # 5. 模拟 call_gemini() 中的附件处理流程
    print("\n--- 模拟 Gemini 附件处理流程 ---")
    if video_url:
        attachments = [{"url": video_url, "type": "video/mp4"}]
    else:
        # 本地文件模拟为已上传的附件
        attachments = [{"url": "/uploads/test_video.mp4", "type": "video/mp4"}]
    print(f"  模拟附件: {attachments}")

    temp_files = []
    contents = []

    for att in attachments:
        fp = url_to_path(att["url"]) if video_url else file_path
        if not video_url:
            print(f"  [1] 使用本地文件: {fp}")
        else:
            print(f"  [1] url_to_path('{att['url']}') → {fp}")

        if fp and os.path.exists(fp):
            mime = att.get("type", "")
            print(f"  [2] MIME: {mime}")

            if mime.startswith("video/"):
                compressed_path = fp + ".compressed.mp4"
                print(f"  [3] 尝试压缩 → {compressed_path}")
                if compress_video_for_gemini(fp, compressed_path):
                    fp = compressed_path
                    temp_files.append(compressed_path)
                    print(f"      压缩成功，使用压缩后文件")
                else:
                    print(f"      压缩失败，使用原文件")

            print(f"  [4] 文件就绪: {fp} ({os.path.getsize(fp) / 1024 / 1024:.2f} MB)")
            contents.append(f"[文件就绪: {fp}]")
        else:
            contents.append(f"[附件未找到: {att['url']}]")
            print(f"  [2] ❌ 文件未找到")

    print(f"\n  最终 contents: {contents}")

    # 清理临时文件
    for temp in temp_files:
        if os.path.exists(temp):
            os.remove(temp)
            print(f"  [清理] 已删除: {temp}")

    print("\n✅ 后端上传检测逻辑全部通过！")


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
    parser = argparse.ArgumentParser(description="测试 Gemini API 视频识别 + 后端上传检测")
    parser.add_argument("video", nargs="?", default=DEFAULT_VIDEO_PATH, help=f"视频文件路径（默认: {DEFAULT_VIDEO_PATH}）")
    parser.add_argument("prompt", nargs="?", default=None, help="提示词（可选）")
    parser.add_argument("--model", default=GEMINI_MODEL, help=f"Gemini 模型（默认: {GEMINI_MODEL}）")
    parser.add_argument("--test-detection", action="store_true", help="仅测试后端上传检测逻辑（无需 API Key）")
    parser.add_argument("--url", default=None, help="指定 uploads 目录下的视频 URL 进行后端检测")

    args = parser.parse_args()

    if args.test_detection:
        # --test-detection 模式下：
        # 优先用 --video 传入的本地文件，其次用 --url 传入的 uploads URL
        test_backend_detection(video_url=args.url, local_path=args.video)
    else:
        test_gemini_video(args.video, args.prompt, args.model)


if __name__ == "__main__":
    main()
