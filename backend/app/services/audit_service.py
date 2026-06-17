"""审计日志服务：记录关键操作（删除/状态切换等）。

调用方应在事务内调用 log_audit，使其与业务变更一起提交或回滚。
"""

from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog


async def log_audit(
    db: AsyncSession,
    action: str,
    operator_id: Optional[int] = None,
    **details: Any,
) -> None:
    """写入一条审计日志。

    Args:
        db: 异步会话（调用方负责 commit）。
        action: 操作类型，建议使用 "<动词>_<对象>" 格式，如 "delete_submission"。
        operator_id: 操作者 ID（执行删除/修改的人）。匿名操作可传 None。
            参数特意命名为 operator_id 而非 user_id，避免与审计目标实体
            （如 submission.user_id）的 user_id 字段在 details 中撞名。
        **details: 任意结构化细节（目标实体的 id、属性等），序列化为 JSON 存入 details 列。
    """
    db.add(
        AuditLog(
            action=action,
            user_id=operator_id,
            details=details or None,
        )
    )
    await db.flush()
