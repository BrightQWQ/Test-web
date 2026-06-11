import logging
import logging.handlers
import os
import sys
from pathlib import Path

from app.core.config import settings


def setup_logging() -> logging.Logger:
    """初始化应用日志系统。

    多路输出：
    - 控制台：带颜色，开发时查看
    - 文件：按天滚动，保留 14 天
    """
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)

    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    # 根 logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # 清除已有的 handler（避免重复）
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    formatter = logging.Formatter(settings.LOG_FORMAT)

    # 1. 控制台输出（带颜色）
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(_ColoredFormatter(settings.LOG_FORMAT))
    root_logger.addHandler(console_handler)

    # 2. 文件输出（按天滚动）
    file_handler = logging.handlers.TimedRotatingFileHandler(
        filename=log_dir / "app.log",
        when="midnight",
        interval=1,
        backupCount=14,
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    # 让后缀为 YYYY-MM-DD
    file_handler.suffix = "%Y-%m-%d"
    root_logger.addHandler(file_handler)

    # 降低第三方库的日志级别
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

    return root_logger


class _ColoredFormatter(logging.Formatter):
    """带 ANSI 颜色的控制台日志格式器。"""

    _COLORS = {
        "DEBUG": "\033[36m",     # cyan
        "INFO": "\033[32m",      # green
        "WARNING": "\033[33m",   # yellow
        "ERROR": "\033[31m",     # red
        "CRITICAL": "\033[35m",  # magenta
    }
    _RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        original = record.levelname
        log_color = self._COLORS.get(original, self._RESET)
        record.levelname = f"{log_color}{original}{self._RESET}"
        try:
            return super().format(record)
        finally:
            record.levelname = original
