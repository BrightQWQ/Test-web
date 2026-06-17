"""验证后端 call_gemini() 集成 thinking_level 是否生效。

直接调用 app.services.ai_service.call_gemini，确认配置链路完整：
    backend/.env → config.py:settings → ai_service.call_gemini → Gemini API
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv
load_dotenv(BACKEND_DIR / ".env")

from app.core.config import settings
from app.services.ai_service import call_gemini


def test_call_gemini_with_thinking():
    print("\n=== 当前配置 ===")
    print(f"GEMINI_MODEL          = {settings.GEMINI_MODEL!r}")
    print(f"GEMINI_THINKING_LEVEL = {settings.GEMINI_THINKING_LEVEL!r}")

    text = call_gemini("用一句话解释量子纠缠。")
    assert text, "返回内容为空"

    print("\n=== Gemini 响应 ===")
    print(text)


if __name__ == "__main__":
    test_call_gemini_with_thinking()
