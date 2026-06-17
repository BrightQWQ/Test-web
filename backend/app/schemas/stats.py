from typing import List
from pydantic import BaseModel


class DashboardStats(BaseModel):
    """数据看板统计响应模型。"""
    total_tasks: int
    total_submissions: int
    total_templates: int
    published_tasks: int
    completed_tasks: int
    recent_tasks: List["TestTaskResponse"]
    recent_submissions: List["SubmissionResponse"]
