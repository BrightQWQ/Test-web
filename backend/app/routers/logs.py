import logging
from fastapi import APIRouter

from app.schemas.log import LogBatch

router = APIRouter()

logger = logging.getLogger("frontend")


@router.post("/batch")
async def receive_logs(data: LogBatch):
    """接收前端批量上报的日志。"""
    for entry in data.batch:
        level = entry.level.upper()
        msg = f"[前端] {entry.message}"
        extra = entry.context or {}
        if entry.error:
            extra["error_name"] = entry.error.get("name")
            extra["error_message"] = entry.error.get("message")
            extra["stack"] = entry.error.get("stack")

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
