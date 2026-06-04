"""Pydantic schemas 兼容重导出层。

所有 schema 已拆分为独立文件，此处保留旧 import 路径的兼容性。
推荐新路径：from app.schemas import UserResponse
"""

from app.schemas.auth import *
from app.schemas.template import *
from app.schemas.zone import *
from app.schemas.task import *
from app.schemas.submission import *
from app.schemas.upload import *
from app.schemas.stats import *

# 解析跨模块的前向引用（兼容旧 import 路径）
TestTaskResponse.model_rebuild()
SubmissionResponse.model_rebuild()
DashboardStats.model_rebuild()
