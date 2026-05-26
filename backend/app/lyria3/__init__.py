"""Lyria 3 音乐生成与分析模块。

提供对 Google Lyria (lyria-3-pro-preview) 和 Gemini (gemini-3-flash-preview) 的调用封装。
"""

from .generate import generate_music
from .analyze import analyze_audio

__all__ = ["generate_music", "analyze_audio"]
