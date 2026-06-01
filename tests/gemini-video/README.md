# Gemini 视频识别测试脚本

用于直接测试 Gemini API 对视频文件的理解和识别能力。

## 依赖

```bash
pip install google-genai python-dotenv imageio-ffmpeg
```

或从 backend 目录安装：

```bash
cd backend
pip install -r requirements.txt
```

## 用法

脚本默认读取同目录下的 `test_video.mp4`，可直接运行：

```bash
# 直接运行（使用默认视频 + 默认提示词）
python test_gemini_video.py
```

如需指定其他视频路径或提示词：

```bash
# 指定视频路径（使用默认提示词）
python test_gemini_video.py "D:\\videos\\sample.mp4"

# 自定义提示词
python test_gemini_video.py "D:\\videos\\sample.mp4" "描述视频中发生了什么"
python test_gemini_video.py "D:\\videos\\sample.mp4" "提取视频中的所有文字"
python test_gemini_video.py "D:\\videos\\sample.mp4" "总结视频的主要内容"

# 指定模型
python test_gemini_video.py "D:\\videos\\sample.mp4" "描述视频" --model gemini-2.0-flash
```

> 提示：修改脚本中的 `DEFAULT_VIDEO_PATH` 变量可更改默认视频路径。

## 功能说明

- 自动读取 `backend/.env` 中的 `GEMINI_API_KEY` 和 `GEMINI_MODEL`
- 视频上传前自动压缩（480p/2fps），减少 token 消耗
- 自动等待 Google 服务端处理视频文件
- 测试完成后自动清理临时压缩文件
