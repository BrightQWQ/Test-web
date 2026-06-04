"""ORM 模型兼容重导出层。

所有模型已拆分为独立文件，此处保留旧 import 路径的兼容性。
推荐新路径：from app.models import User
"""

from app.models.user import User
from app.models.template import TestTemplate
from app.models.zone import Zone
from app.models.task import TestTask
from app.models.submission import Submission, SubmissionFile, SubmissionFieldValue
from app.models.audit import AuditLog

__all__ = [
    "User",
    "TestTemplate",
    "Zone",
    "TestTask",
    "Submission",
    "SubmissionFile",
    "SubmissionFieldValue",
    "AuditLog",
]
