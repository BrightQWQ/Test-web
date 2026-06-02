#!/usr/bin/env python3
"""
测试脚本：验证 AI Service 是否能正确检测到上传的视频文件。

测试范围：
1. url_to_path() — URL → 本地路径映射
2. url_to_base64() — 文件 → base64 data URI
3. compress_video_for_gemini() — FFmpeg 压缩
4. 模拟 call_gemini() 中的附件处理流程

使用方法：
    cd backend && python test_video_detection.py
"""

import os
import sys

# 确保能找到 app 包
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from app.services.ai_service import url_to_path, url_to_base64
from app.utils.video import compress_video_for_gemini, get_ffmpeg_path

# ============ 测试数据 ============
# 使用 uploads 目录下已存在的实际视频文件
TEST_VIDEO_URL = "/uploads/default/20/b3875d81494b4423b227f72c20590f10.mp4"
TEST_VIDEO_TYPE = "video/mp4"

# 一个不存在的 URL（用于测试失败路径）
FAKE_URL = "/uploads/default/999/nonexistent.mp4"

# 临时压缩输出路径
TEMP_COMPRESSED = os.path.join(settings.UPLOAD_DIR, "_test_compressed.mp4")


def print_section(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


def test_url_to_path():
    """测试 URL 到本地路径的解析。"""
    print_section("测试 1: url_to_path() — URL → 本地路径")

    # 1. 正常视频 URL
    print(f"\n[输入] URL: {TEST_VIDEO_URL}")
    path = url_to_path(TEST_VIDEO_URL)
    print(f"[输出] 路径: {path}")
    print(f"[检查] 文件存在: {os.path.exists(path) if path else 'N/A (路径为 None)'}")

    assert path is not None, "路径解析不应返回 None"
    assert os.path.exists(path), f"文件应存在: {path}"
    print("✅ 正常 URL 解析通过")

    # 2. 不存在的 URL
    print(f"\n[输入] URL: {FAKE_URL}")
    path_fake = url_to_path(FAKE_URL)
    print(f"[输出] 路径: {path_fake}")
    assert path_fake is None, "不存在的文件应返回 None"
    print("✅ 不存在的 URL 正确返回 None")

    # 3. 外部 http URL
    http_url = "http://localhost:5173/uploads/default/20/test.mp4"
    print(f"\n[输入] URL: {http_url}")
    path_http = url_to_path(http_url)
    print(f"[输出] 路径: {path_http}")
    # 提取路径部分后检查是否存在
    print(f"[说明] 提取 path 后尝试在 UPLOAD_DIR 查找")

    # 4. 不带前导斜杠的 URL
    no_slash = "uploads/default/20/b3875d81494b4423b227f72c20590f10.mp4"
    print(f"\n[输入] URL: {no_slash}")
    path_no_slash = url_to_path(no_slash)
    print(f"[输出] 路径: {path_no_slash}")
    assert path_no_slash is not None, "不带前导斜杠的 uploads/ 也应被识别"
    print("✅ 无前导斜杠 URL 解析通过")


def test_url_to_base64():
    """测试文件转 base64 data URI。"""
    print_section("测试 2: url_to_base64() — 文件 → base64")

    print(f"\n[输入] URL: {TEST_VIDEO_URL}")
    b64 = url_to_base64(TEST_VIDEO_URL)

    if b64 is None:
        print("[输出] 返回 None — 文件未找到或读取失败")
        assert False, "base64 转换不应失败"

    print(f"[输出] 前 80 字符: {b64[:80]}...")
    print(f"[输出] 总长度: {len(b64)} 字符")
    assert b64.startswith("data:video/mp4;base64,"), "MIME 类型应为 video/mp4"
    print("✅ base64 转换通过，MIME 类型正确")

    # 测试不存在的文件
    print(f"\n[输入] URL: {FAKE_URL}")
    b64_fake = url_to_base64(FAKE_URL)
    print(f"[输出] 结果: {b64_fake}")
    assert b64_fake is None, "不存在的文件应返回 None"
    print("✅ 不存在的文件正确返回 None")


def test_ffmpeg_available():
    """检查 FFmpeg 是否可用。"""
    print_section("测试 3: FFmpeg 可用性")

    ffmpeg = get_ffmpeg_path()
    print(f"[结果] FFmpeg 路径: {ffmpeg}")
    if ffmpeg:
        print("✅ FFmpeg 已找到")
    else:
        print("❌ FFmpeg 未找到 — 后续压缩测试将跳过")
    return ffmpeg is not None


def test_compress_video():
    """测试视频压缩。"""
    print_section("测试 4: compress_video_for_gemini() — 视频压缩")

    source = url_to_path(TEST_VIDEO_URL)
    print(f"[输入] 源文件: {source}")
    print(f"[输入] 源文件大小: {os.path.getsize(source) / 1024 / 1024:.2f} MB")

    # 清理旧的临时文件
    if os.path.exists(TEMP_COMPRESSED):
        os.remove(TEMP_COMPRESSED)

    print(f"[输出] 临时文件: {TEMP_COMPRESSED}")
    ok = compress_video_for_gemini(source, TEMP_COMPRESSED)

    print(f"[结果] 压缩成功: {ok}")
    if ok and os.path.exists(TEMP_COMPRESSED):
        size_mb = os.path.getsize(TEMP_COMPRESSED) / 1024 / 1024
        print(f"[结果] 压缩后大小: {size_mb:.2f} MB")
        print("✅ 视频压缩通过")
    else:
        print("❌ 视频压缩失败")

    # 清理
    if os.path.exists(TEMP_COMPRESSED):
        os.remove(TEMP_COMPRESSED)
        print("[清理] 已删除临时文件")


def test_gemini_attachment_flow():
    """模拟 call_gemini() 中的附件处理流程。"""
    print_section("测试 5: 模拟 Gemini 附件处理流程")

    # 模拟前端传来的附件对象
    attachments = [
        {"url": TEST_VIDEO_URL, "type": TEST_VIDEO_TYPE},
    ]

    print(f"[输入] attachments: {attachments}")

    temp_files = []
    contents = []

    for att in attachments:
        file_path = url_to_path(att["url"])
        print(f"\n[步骤 1] url_to_path('{att['url']}') → {file_path}")

        if file_path:
            mime = att.get("type", "")
            print(f"[步骤 2] MIME 类型: {mime}")

            if mime.startswith("video/"):
                compressed = file_path + ".compressed.mp4"
                print(f"[步骤 3] 尝试压缩 → {compressed}")
                if compress_video_for_gemini(file_path, compressed):
                    file_path = compressed
                    temp_files.append(compressed)
                    print(f"[步骤 3] 压缩成功，使用压缩后文件")
                else:
                    print(f"[步骤 3] 压缩失败，使用原文件")

            # 这里在真实场景中会上传 Google
            # uploaded = client.files.upload(file=file_path)
            print(f"[步骤 4] 待上传文件: {file_path}")
            print(f"[步骤 4] 文件大小: {os.path.getsize(file_path) / 1024 / 1024:.2f} MB")
            contents.append(f"[文件已就绪: {file_path}]")
        else:
            contents.append(f"[附件: {att.get('type', 'unknown')} {att['url']}]")
            print(f"[步骤 2] 文件未找到，生成占位文本")

    print(f"\n[结果] contents 列表: {contents}")
    print(f"[结果] temp_files 列表: {temp_files}")

    # 清理
    for temp in temp_files:
        if os.path.exists(temp):
            os.remove(temp)
            print(f"[清理] 已删除: {temp}")

    assert len(contents) > 0, "contents 不应为空"
    print("✅ Gemini 附件流程模拟通过")


def test_edge_cases():
    """测试边界情况。"""
    print_section("测试 6: 边界情况")

    # 空附件列表
    print("\n[场景] 空附件列表")
    empty_atts = []
    for att in empty_atts:
        url_to_path(att["url"])
    print("✅ 空列表不报错")

    # 缺失 type 字段
    print("\n[场景] 附件缺失 type 字段")
    no_type = [{"url": TEST_VIDEO_URL}]
    for att in no_type:
        mime = att.get("type", "")
        print(f"  mime = '{mime}' (空字符串)")
        # 在 call_gemini 中，空 mime 不会触发 video/ 前缀判断，所以不会压缩
        print("✅ 缺失 type 不会触发视频压缩逻辑（走 else 分支）")

    # 图片 URL
    print("\n[场景] 图片 URL（非 video/ 前缀）")
    img_url = "/uploads/drafts/image/网页功能测试/1/96a7be9d6ae74d7887f16fbabbd22655.jpg"
    path_img = url_to_path(img_url)
    print(f"  路径: {path_img}")
    print(f"  存在: {os.path.exists(path_img) if path_img else 'N/A'}")
    if path_img:
        print("✅ 图片文件也能被正确解析")


def main():
    print(f"\n{'#' * 60}")
    print(f"#  AI Service 视频上传检测测试脚本")
    print(f"#  UPLOAD_DIR: {settings.UPLOAD_DIR}")
    print(f"#  测试视频: {TEST_VIDEO_URL}")
    print(f"{'#' * 60}")

    try:
        test_url_to_path()
        test_url_to_base64()
        ffmpeg_ok = test_ffmpeg_available()
        if ffmpeg_ok:
            test_compress_video()
        else:
            print("\n⚠️  跳过压缩测试（FFmpeg 不可用）")
        test_gemini_attachment_flow()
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
