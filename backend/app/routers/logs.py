import logging
from fastapi import APIRouter

from app.schemas.log import LogBatch

router = APIRouter()

logger = logging.getLogger("frontend")

# Python LogRecord 保留属性，不能出现在 extra 中
_RESERVED = frozenset(
    "name msg args levelname levelno pathname filename module lineno "
    "funcName created msecs relativepathname thread threadName "
    "process processName exc_info exc_text stack_info lineno".split()
)


def _safe_extra(context: dict | None, error: dict | None) -> dict:
    """构建安全的 extra 字典，避免与 LogRecord 保留属性冲突。"""
    result: dict = {}
    for key, value in (context or {}).items():
        # 冲突键加前缀
        safe_key = f"ctx_{key}" if key in _RESERVED else key
        result[safe_key] = value
    if error:
        result["error_name"] = error.get("name")
        result["error_message"] = error.get("message")
        result["error_stack"] = error.get("stack")
    return result


@router.post("/batch")
async def receive_logs(data: LogBatch):
    """接收前端批量上报的日志。"""
    for entry in data.batch:
        level = entry.level.upper()
        msg = f"[前端] {entry.message}"
        extra = _safe_extra(entry.context, entry.error)

        if level == "DEBUG":
            logger.debug(msg, extra=extra)
        elif level == "INFO":
            logger.info(msg, extra=extra)
        elif level == "WARN" or level == "WARNING":
            logger.warning(msg, extra=extra)
        elif level == "ERROR":
            logger.error(msg, extra=extra)
        elif level == "FATAL" or level == "CRITICAL":
            logger.critical(msg, extra=extra)
        else:
            logger.info(msg, extra=extra)

    return {"received": len(data.batch)}
