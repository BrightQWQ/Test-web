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


def _build_message(entry) -> str:
    """把 context 和 error 详情拼到 message 里，避免被 LOG_FORMAT 丢弃。

    原本这些信息挂在 LogRecord.extra 上，但当前 LOG_FORMAT
    只渲染 %(message)s，导致 stack/error_message/context 全部丢失。
    """
    msg = f"[前端] {entry.message}"

    detail_lines: list[str] = []

    if entry.context:
        ctx_parts = [f"{k}={v}" for k, v in entry.context.items() if v is not None]
        if ctx_parts:
            detail_lines.append("Context: " + " ".join(ctx_parts))

    if entry.error:
        err_name = entry.error.get("name") or "Error"
        err_msg = entry.error.get("message") or ""
        detail_lines.append(f"{err_name}: {err_msg}")
        err_stack = entry.error.get("stack")
        if err_stack:
            # 截断超长 stack，避免单条日志撑爆文件
            if len(err_stack) > 2000:
                err_stack = err_stack[:2000] + "\n...(truncated)"
            detail_lines.append("Stack:\n" + err_stack)

    if detail_lines:
        msg += "\n  " + "\n  ".join(detail_lines)

    return msg


@router.post("/batch")
async def receive_logs(data: LogBatch):
    """接收前端批量上报的日志。"""
    for entry in data.batch:
        level = entry.level.upper()
        msg = _build_message(entry)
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
