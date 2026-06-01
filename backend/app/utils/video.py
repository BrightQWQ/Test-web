import os
import re
import shutil
import subprocess
import tempfile
import uuid
from typing import List, Optional

from app.core.config import settings


def get_ffmpeg_path() -> Optional[str]:
    """获取 FFmpeg 可执行文件路径。"""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        for cmd in ["ffmpeg", "ffmpeg.exe"]:
            path = shutil.which(cmd)
            if path:
                return path
        return None


def _run_ffmpeg(cmd: List[str]) -> bool:
    """执行 FFmpeg 命令，返回是否成功。"""
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=300)
        stderr = result.stderr.decode("utf-8", errors="replace") if result.stderr else ""
        if result.returncode != 0:
            print(f"[FFmpeg 错误] {stderr}")
        return result.returncode == 0
    except Exception as e:
        print(f"[FFmpeg 异常] {e}")
        return False


def _get_video_duration(path: str) -> float:
    """通过 FFmpeg 获取视频时长（秒），失败返回 0。"""
    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
        return 0.0
    cmd = [ffmpeg, "-i", path]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=30)
        stderr = result.stderr.decode("utf-8", errors="replace") if result.stderr else ""
        match = re.search(r"Duration:\s+(\d+):(\d+):(\d+\.\d+)", stderr)
        if match:
            h, m, s = map(float, match.groups())
            return h * 3600 + m * 60 + s
    except Exception:
        pass
    return 0.0


def trim_segment(input_path: str, output_path: str, start: float, end: float) -> bool:
    """裁剪视频片段（H.264/AAC 重新编码）。"""
    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
        return False

    duration = end - start
    cmd = [
        ffmpeg, "-y",
        "-ss", str(start),
        "-i", input_path,
        "-t", str(duration),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        output_path,
    ]
    success = _run_ffmpeg(cmd)
    return success and os.path.exists(output_path)


def concat_segments(segment_paths: List[str], output_path: str) -> bool:
    """合并多个视频片段。单段时直接复制。"""
    if len(segment_paths) == 0:
        return False

    if len(segment_paths) == 1:
        shutil.copy2(segment_paths[0], output_path)
        return True

    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
        return False

    # concat demuxer 文件列表（强制使用 LF 换行，避免 Windows CRLF 导致 FFmpeg 解析错误）
    list_lines = [f"file '{path.replace(chr(92), '/')}'" for path in segment_paths]
    list_content = "\n".join(list_lines) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8", newline="\n") as f:
        f.write(list_content)
        list_file = f.name

    print(f"[concat] list_file={list_file}")
    print(f"[concat] content=\n{list_content}")

    try:
        cmd = [
            ffmpeg, "-y", "-f", "concat", "-safe", "0",
            "-i", list_file,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            output_path,
        ]
        success = _run_ffmpeg(cmd)
        print(f"[concat] success={success}, output exists={os.path.exists(output_path)}")
        return success and os.path.exists(output_path)
    finally:
        if os.path.exists(list_file):
            os.remove(list_file)


def apply_audio_filter(input_path: str, output_path: str, mode: str) -> bool:
    """应用音频滤镜。

    keep: 直接复制
    mute: 去掉音轨
    video_black: 视频替换为黑屏，保留音轨
    """
    if mode not in ("mute", "video_black"):
        shutil.copy2(input_path, output_path)
        return True

    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
        return False

    if mode == "mute":
        cmd = [
            ffmpeg, "-y", "-i", input_path,
            "-c:v", "copy", "-an",
            "-movflags", "+faststart",
            output_path,
        ]
    else:  # video_black
        cmd = [
            ffmpeg, "-y", "-i", input_path,
            "-f", "lavfi", "-i", "color=c=black:s=1280x720:r=30",
            "-shortest",
            "-map", "1:v:0",      # 视频取黑屏输入
            "-map", "0:a:0?",     # 音频取原视频（? = 可选，无音频时不报错）
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "copy",
            "-movflags", "+faststart",
            output_path,
        ]

    success = _run_ffmpeg(cmd)
    return success and os.path.exists(output_path)


def _sanitize_dirname(name: str) -> str:
    """将分区名称清理为安全的目录名。"""
    return re.sub(r"[^\w\-一-鿿]", "_", name).strip("_") or "default"


def _extract_filename_from_url(url: str) -> str:
    """从 URL 中提取文件名。"""
    return url.split("/")[-1]


def _url_to_path(url: str) -> Optional[str]:
    """将 /uploads/... URL 转换为本地绝对路径。"""
    if url.startswith("/uploads/"):
        relative = url[len("/uploads/"):]
        path = os.path.join(settings.UPLOAD_DIR, relative)
        return path if os.path.exists(path) else None
    return None


def compress_video_for_gemini(input_path: str, output_path: str) -> bool:
    """用 FFmpeg 压缩视频，降低分辨率和帧率以减少 Gemini token。

    目标：480p 分辨率，2fps，单声道音频。
    """
    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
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
        return result.returncode == 0 and os.path.exists(output_path)
    except Exception:
        return False


def process_video_editor(value: dict, submission_id: int, zone_name: str = "") -> dict:
    """处理 video_editor 字段：裁剪片段、合并、音频处理。

    视频文件应已被 _move_files_to_submission_dir 移动到 submission 目录。
    返回更新后的 value（video.url 指向最终文件）。
    """
    video_info = value.get("video", {})
    if not video_info or not video_info.get("url"):
        return value

    video_path = _url_to_path(video_info["url"])
    if not video_path:
        return value

    segments = value.get("segments", [])
    audio_mode = value.get("audio_mode", "keep")

    if not segments and audio_mode == "keep":
        # 无需处理
        return value

    # 如果没有 segments 但有音频处理，把整个视频作为一个片段
    if not segments:
        segments = [{"start": 0, "end": 0}]

    zone_dir = _sanitize_dirname(zone_name) if zone_name else "default"
    base_dir = os.path.join(settings.UPLOAD_DIR, "results", "video", zone_dir, str(submission_id))

    # 优化：单一片段覆盖整个视频且无需音频处理时，直接跳过
    if len(segments) == 1 and audio_mode == "keep":
        seg = segments[0]
        start = seg.get("start", 0) if isinstance(seg, dict) else 0
        end = seg.get("end", 0) if isinstance(seg, dict) else 0
        if start == 0 and end == 0:
            return value
        if start == 0:
            duration = _get_video_duration(video_path)
            if duration > 0 and abs(end - duration) < 0.5:
                return value

    # 1. 裁剪每个 segment
    temp_segments: List[str] = []
    print(f"[video_editor] 开始处理 {len(segments)} 个片段")
    for i, seg in enumerate(segments):
        start = seg.get("start", 0) if isinstance(seg, dict) else 0
        end = seg.get("end", 0) if isinstance(seg, dict) else 0
        print(f"[video_editor] 片段 {i}: start={start}, end={end}")

        # end=0 且是单一片段（无裁剪需求但需音频处理）
        if end == 0 and len(segments) == 1 and audio_mode == "keep":
            print(f"[video_editor] 片段 {i} 跳过（单片段无裁剪且 keep）")
            continue

        if end <= start:
            print(f"[video_editor] 片段 {i} 跳过（end <= start）")
            continue

        seg_path = os.path.join(base_dir, f"_seg_{i}_{uuid.uuid4().hex[:8]}.mp4")
        ok = trim_segment(video_path, seg_path, start, end)
        print(f"[video_editor] 片段 {i} 裁剪结果: {ok}, path={seg_path}")
        if ok:
            temp_segments.append(seg_path)

    print(f"[video_editor] 裁剪成功 {len(temp_segments)}/{len(segments)} 个片段")

    # 如果没有裁剪出任何片段，但需要做音频处理，直接把原视频作为输入
    if not temp_segments:
        temp_segments = [video_path]
        print(f"[video_editor] 无裁剪片段，使用原视频")

    # 2. 合并（或复制单段）
    merged_path = os.path.join(base_dir, f"_merged_{uuid.uuid4().hex[:8]}.mp4")
    print(f"[video_editor] 开始合并 {len(temp_segments)} 个片段 -> {merged_path}")
    if not concat_segments(temp_segments, merged_path):
        # 清理临时文件
        for p in temp_segments:
            if p != video_path and os.path.exists(p):
                os.remove(p)
        if os.path.exists(merged_path):
            os.remove(merged_path)
        print("[video_editor] 合并失败，返回原值")
        return value

    # 3. 音频处理
    output_dir = os.path.join(base_dir, "edited")
    os.makedirs(output_dir, exist_ok=True)

    # 清理旧的 edited 文件
    for f in os.listdir(output_dir):
        if f.startswith("edited_") and f.endswith(".mp4"):
            try:
                os.remove(os.path.join(output_dir, f))
            except OSError:
                pass

    output_filename = f"edited_{uuid.uuid4().hex[:8]}.mp4"
    output_path = os.path.join(output_dir, output_filename)
    print(f"[video_editor] 音频处理 mode={audio_mode} -> {output_path}")
    if not apply_audio_filter(merged_path, output_path, audio_mode):
        # 清理
        for p in temp_segments:
            if p != video_path and os.path.exists(p):
                os.remove(p)
        if os.path.exists(merged_path):
            os.remove(merged_path)
        print("[video_editor] 音频处理失败，返回原值")
        return value

    # 4. 清理临时文件（保留原始视频，防止前端再次提交旧 URL 时找不到文件）
    for p in temp_segments:
        if p != video_path and os.path.exists(p):
            os.remove(p)
    if os.path.exists(merged_path):
        os.remove(merged_path)
    # 不删除原始视频：前端 formData 可能未同步更新，后续自动保存会再次发送旧 URL
    # if os.path.exists(video_path):
    #     os.remove(video_path)

    # 5. 更新 value（清空 segments 防止重复处理，标记已处理）
    result = dict(value)
    result["video"] = dict(video_info)
    result["video"]["url"] = f"/uploads/results/video/{zone_dir}/{submission_id}/edited/{output_filename}"
    result["video"]["filename"] = output_filename
    result["video"]["type"] = "video/mp4"
    # 清空 segments 和 audio_mode，避免对已处理视频再次裁剪
    result["segments"] = []
    result["audio_mode"] = "keep"
    return result
