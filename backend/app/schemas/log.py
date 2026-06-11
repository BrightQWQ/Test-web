from pydantic import BaseModel
from typing import Optional


class LogEntry(BaseModel):
    """前端上报的日志条目。"""

    timestamp: str
    level: str
    message: str
    context: Optional[dict] = None
    error: Optional[dict] = None


class LogBatch(BaseModel):
    """前端批量上报的日志。"""

    batch: list[LogEntry]
