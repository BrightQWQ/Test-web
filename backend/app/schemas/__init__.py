"""Pydantic schemas 包入口。

按依赖顺序导入各模块，确保前向引用正确解析。
"""

from app.schemas.auth import *
from app.schemas.template import *
from app.schemas.zone import *
from app.schemas.task import *
from app.schemas.submission import *
from app.schemas.upload import *
from app.schemas.stats import *

# 解析跨模块的前向引用
TestTaskResponse.model_rebuild()
SubmissionResponse.model_rebuild()
DashboardStats.model_rebuild()
