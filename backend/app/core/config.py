from pydantic_settings import BaseSettings
from pathlib import Path
from typing import List


# 基于 config.py 的位置计算 backend 根目录
_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """应用配置类，自动从 backend/.env 文件加载环境变量。

    优先级：环境变量 > .env 文件 > 默认值
    """

    # 数据库连接（开发用 SQLite，生产可换 PostgreSQL）
    DATABASE_URL: str = "sqlite+aiosqlite:///./dev.db"

    # JWT 安全配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 默认 7 天

    # CORS 跨域配置（逗号分隔多个来源）
    CORS_ORIGINS: str = "http://localhost:5173"

    # 生成绝对链接时的基础 URL（用于导出 Excel/HTML 中的媒体链接）
    BASE_URL: str = "http://localhost:5173"

    # 文件上传配置（固定为 backend/uploads，不受启动工作目录影响）
    UPLOAD_DIR: str = str(_BACKEND_ROOT / "uploads")
    MAX_FILE_SIZE: int = 314572800  # 300MB

    # 日志配置
    LOG_LEVEL: str = "INFO"  # DEBUG / INFO / WARNING / ERROR / CRITICAL
    LOG_DIR: str = str(_BACKEND_ROOT / "logs")
    LOG_FORMAT: str = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"

    # Qwen (Dashscope) AI 配置
    QWEN_API_KEY: str = ""
    QWEN_MODEL: str = "qwen-vl-plus"
    QWEN_MAX_TOKENS: int = 1500
    QWEN_ENABLE: bool = False

    # Lyria (Google AI Music) 配置
    LYRIA_API_KEY: str = ""
    LYRIA_ENABLE: bool = False

    # Gemini AI 配置
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    GEMINI_ENABLE: bool = False
    # 思考等级，仅 Gemini 3.x 生效：low / medium / high
    GEMINI_THINKING_LEVEL: str = "medium"

    @property
    def cors_origin_list(self) -> List[str]:
        """将 CORS_ORIGINS 字符串解析为列表。"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    def model_post_init(self, __context):
        # .env 中可能配置相对路径（如 UPLOAD_DIR=uploads），确保转为绝对路径
        path = Path(self.UPLOAD_DIR)
        if not path.is_absolute():
            self.UPLOAD_DIR = str((_BACKEND_ROOT / path).resolve())

    class Config:
        env_file = ".env"
        extra = "ignore"  # 忽略未定义的环境变量，避免报错


# 全局配置单例
settings = Settings()
