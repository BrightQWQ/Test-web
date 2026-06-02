#!/usr/bin/env python3
"""
端到端测试：验证前端上传 → 后端 AI Service 视频检测完整链路。

用法:
    cd tests/gemini-video && python test_e2e_upload_detection.py

测试内容：
1. 模拟 upload.py 返回的 URL 格式
2. 验证 url_to_path 能正确解析这些 URL
3. 验证 url_to_base64 能正确读取文件
4. 验证 compress_video_for_gemini 能正常压缩
5. 检查前后端 URL 格式是否一致
"""

import os
import sys
import uuid

# 将 backend 加入路径
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, BACKEND_DIR)

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from app.core.config import settings
from app.services.ai_service import url_to_path, url_to_base64
from app.utils.video import compress_video_for_gemini

TEST_VIDEO = os.path.join(os.path.dirname(__file__), "test_video.mp4")
UPLOAD_DIR = settings.UPLOAD_DIR


def print_section(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


def simulate_upload_return_url(media_type: str, user_id: int, filename: str) -> str:
    """模拟 upload.py 返回的 URL 格式。"""
    # upload.py 第 72 行: url=f"/uploads/uploads/{media_type}/{user_id}/{unique_name}"
    return f"/uploads/uploads/{media_type}/{user_id}/{filename}"


def simulate_frontend_fullurl(url: str, origin: str = "http://localhost:5173") -> str:
    """模拟前端 useAIChat.ts 中 fullUrl() 的逻辑。"""
    if url.startswith("http"):
        return url
    return origin + url


def test_url_format_consistency():
    """测试前后端 URL 格式一致性。"""
    print_section("测试 1: 前后端 URL 格式一致性")

    # 先创建一个模拟文件（因为 url_to_path 会检查文件是否存在）
    test_dir = os.path.join(UPLOAD_DIR, "uploads", "video", "1")
    os.makedirs(test_dir, exist_ok=True)
    test_file = os.path.join(test_dir, "test.mp4")
    with open(test_file, "wb") as f:
        f.write(b"\x00\x00\x00\x20ftypisom")  # 伪造 mp4 文件头

    try:
        # 模拟 upload.py 返回的 URL
        upload_url = simulate_upload_return_url("video", 1, "test.mp4")
        print(f"[upload.py 返回] {upload_url}")

        # 模拟前端 fullUrl 拼接
        full_url = simulate_frontend_fullurl(upload_url)
        print(f"[前端 fullUrl]   {full_url}")

        # 后端 url_to_path 解析
        local_path = url_to_path(full_url)
        print(f"[后端 url_to_path] {local_path}")

        expected_path = os.path.normpath(os.path.join(UPLOAD_DIR, "uploads", "video", "1", "test.mp4"))
        actual_norm = os.path.normpath(local_path) if local_path else None
        print(f"[期望路径]       {expected_path}")

        assert actual_norm == expected_path, f"路径不匹配:\n  实际: {actual_norm}\n  期望: {expected_path}"
        print("✅ URL 格式一致，路径解析正确")

        # 也测试不带 http 前缀的直接传入
        local_path2 = url_to_path(upload_url)
        assert os.path.normpath(local_path2) == expected_path, f"直接传入 URL 解析失败: {os.path.normpath(local_path2)}"
        print("✅ 直接传入相对 URL 也能正确解析")
    finally:
        if os.path.exists(test_file):
            os.remove(test_file)


def test_real_file_detection():
    """使用真实视频文件测试完整检测链路。"""
    print_section("测试 2: 真实视频文件检测链路")

    if not os.path.exists(TEST_VIDEO):
        print(f"❌ 测试视频不存在: {TEST_VIDEO}")
        sys.exit(1)

    # 1. 把测试视频复制到 uploads 目录，模拟真实上传
    media_type = "video"
    user_id = 999
    filename = f"test_{uuid.uuid4().hex[:8]}.mp4"
    target_dir = os.path.join(UPLOAD_DIR, "uploads", media_type, str(user_id))
    os.makedirs(target_dir, exist_ok=True)
    target_path = os.path.join(target_dir, filename)

    import shutil
    shutil.copy2(TEST_VIDEO, target_path)
    print(f"[模拟上传] 复制到: {target_path}")
    print(f"[文件大小] {os.path.getsize(target_path) / 1024 / 1024:.2f} MB")

    try:
        # 2. 构造前端传来的 URL
        upload_url = simulate_upload_return_url(media_type, user_id, filename)
        full_url = simulate_frontend_fullurl(upload_url)
        print(f"\n[前端 URL] {full_url}")

        # 3. url_to_path 检测
        print("\n--- url_to_path 检测 ---")
        local_path = url_to_path(full_url)
        print(f"  解析结果: {local_path}")
        assert local_path is not None, "❌ url_to_path 返回 None"
        assert os.path.exists(local_path), f"❌ 文件不存在: {os.path.normpath(local_path)}"
        print("  ✅ 文件路径解析成功")

        # 4. url_to_base64 检测
        print("\n--- url_to_base64 检测 ---")
        b64 = url_to_base64(full_url)
        assert b64 is not None, "❌ url_to_base64 返回 None"
        assert b64.startswith("data:video/mp4;base64,"), f"❌ MIME 类型错误: {b64[:30]}"
        print(f"  总长度: {len(b64)} 字符")
        print("  ✅ base64 转换成功")

        # 5. FFmpeg 压缩检测
        print("\n--- FFmpeg 压缩检测 ---")
        compressed_path = local_path + ".compressed.mp4"
        ok = compress_video_for_gemini(local_path, compressed_path)
        assert ok and os.path.exists(compressed_path), "❌ 压缩失败"
        orig_mb = os.path.getsize(local_path) / 1024 / 1024
        comp_mb = os.path.getsize(compressed_path) / 1024 / 1024
        print(f"  {orig_mb:.2f} MB → {comp_mb:.2f} MB ({(1 - comp_mb / orig_mb) * 100:.1f}%)")
        print("  ✅ 压缩成功")
        os.remove(compressed_path)

        # 6. 模拟 call_gemini 中的完整附件处理流程
        print("\n--- 模拟 call_gemini 附件处理 ---")
        attachments = [{"url": full_url, "type": "video/mp4"}]
        temp_files = []
        contents = []

        for att in attachments:
            fp = url_to_path(att["url"])
            print(f"  [1] url_to_path → {fp}")
            assert fp and os.path.exists(fp), "文件未找到"

            mime = att.get("type", "")
            print(f"  [2] MIME: {mime}")

            if mime.startswith("video/"):
                comp = fp + ".compressed.mp4"
                print(f"  [3] 尝试压缩 → {comp}")
                if compress_video_for_gemini(fp, comp):
                    fp = comp
                    temp_files.append(comp)
                    print("      ✅ 压缩成功")
                else:
                    print("      ⚠️ 压缩失败，使用原文件")

            print(f"  [4] 文件就绪: {fp} ({os.path.getsize(fp) / 1024 / 1024:.2f} MB)")
            contents.append(f"[文件: {os.path.basename(fp)}]")

        print(f"\n  最终 contents: {contents}")
        assert len(contents) > 0, "❌ contents 为空"
        print("  ✅ 附件处理流程通过")

        # 清理临时文件
        for temp in temp_files:
            if os.path.exists(temp):
                os.remove(temp)
                print(f"  [清理] {os.path.basename(temp)}")

        print("\n✅ 端到端视频上传检测全部通过！")

    finally:
        # 清理模拟上传的文件
        if os.path.exists(target_path):
            os.remove(target_path)
            print(f"\n[清理] 已删除模拟上传文件")


def test_edge_cases():
    """测试边界情况。"""
    print_section("测试 3: 边界情况")

    # 1. 空附件
    print("\n--- 空附件列表 ---")
    attachments = []
    for att in attachments:
        url_to_path(att["url"])
    print("  ✅ 空列表不报错")

    # 2. 不存在的 URL
    print("\n--- 不存在的 URL ---")
    fake = "http://localhost:5173/uploads/uploads/video/999/nonexistent.mp4"
    result = url_to_path(fake)
    print(f"  url_to_path('{fake}') → {result}")
    assert result is None, "不存在的文件应返回 None"
    print("  ✅ 正确返回 None")

    # 3. 外部 URL（非 /uploads 路径）
    print("\n--- 外部 URL ---")
    external = "https://example.com/video.mp4"
    result2 = url_to_path(external)
    print(f"  url_to_path('{external}') → {result2}")
    assert result2 is None, "外部 URL 应返回 None"
    print("  ✅ 正确返回 None")

    # 4. 图片 URL（非 video/ 前缀）
    print("\n--- 图片 URL ---")
    img_dir = os.path.join(UPLOAD_DIR, "uploads", "image", "1")
    os.makedirs(img_dir, exist_ok=True)
    img_file = os.path.join(img_dir, "test.jpg")
    with open(img_file, "wb") as f:
        f.write(b"\xff\xd8\xff\xe0\x00\x10JFIF")  # JPEG 文件头

    try:
        img_url = "/uploads/uploads/image/1/test.jpg"
        img_path = url_to_path(img_url)
        print(f"  url_to_path('{img_url}') → {img_path}")
        print(f"  期望: {os.path.join(UPLOAD_DIR, 'uploads', 'image', '1', 'test.jpg')}")
        assert img_path is not None, "图片 URL 应能解析"
        print("  ✅ 图片 URL 解析正确")
    finally:
        if os.path.exists(img_file):
            os.remove(img_file)


def main():
    print(f"{'#' * 60}")
    print(f"#  端到端视频上传检测测试")
    print(f"#  UPLOAD_DIR: {UPLOAD_DIR}")
    print(f"#  TEST_VIDEO: {TEST_VIDEO}")
    print(f"{'#' * 60}")

    try:
        test_url_format_consistency()
        test_real_file_detection()
        test_edge_cases()

        print(f"\n{'#' * 60}")
        print("#  全部测试通过 ✅")
        print(f"{'#' * 60}")

    except AssertionError as e:
        print(f"\n❌ 断言失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 异常: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
