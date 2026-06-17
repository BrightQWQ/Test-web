"""验证 Gemini 3.x thinking_level 参数是否生效。

用法：
    cd D:\\uwu
    python -m pytest tests/test_gemini_thinking.py -s

或直接：
    python tests/test_gemini_thinking.py

需要 backend/.env 里配置：
    GEMINI_API_KEY=AIza...（真实 Gemini Key，不是 Lyria 的）
    GEMINI_MODEL=gemini-3.5-flash（或 3.x 系列）
    GEMINI_THINKING_LEVEL=low|medium|high
"""

import os
import sys
from pathlib import Path

# 复用 tests/conftest.py 的 sys.path 注入（脚本直跑时也能 import app.*）
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv
load_dotenv(BACKEND_DIR / ".env")

from google import genai
from google.genai import types


def test_thinking_level_text_call():
    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip()
    thinking_level = os.getenv("GEMINI_THINKING_LEVEL", "medium").strip().lower()

    assert api_key, "GEMINI_API_KEY 未配置"
    assert thinking_level in {"low", "medium", "high"}, (
        f"GEMINI_THINKING_LEVEL 必须是 low/medium/high，当前为：{thinking_level}"
    )

    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=model_name,
        contents="请解释量子力学，限 50 字。",
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(
                thinking_level=thinking_level,
            )
        ),
    )

    print("\n=== 配置 ===")
    print(f"model          = {model_name}")
    print(f"thinking_level = {thinking_level}")
    print("\n=== 响应 ===")
    print(response.text)


if __name__ == "__main__":
    test_thinking_level_text_call()
