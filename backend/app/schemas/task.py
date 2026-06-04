from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class TestTaskBase(BaseModel):
    """任务基础模型。"""
    title: str
    description: Optional[str] = None
    template_id: int
    zone_id: Optional[int] = None
    status: str = "draft"
    assignees: List[int] = []
    repeatable: bool = False
    deadline: Optional[datetime] = None


class TestTaskCreate(TestTaskBase):
    """创建任务请求模型。"""
    pass


class TestTaskUpdate(BaseModel):
    """更新任务请求模型（所有字段可选）。"""
    title: Optional[str] = None
    description: Optional[str] = None
    zone_id: Optional[int] = None
    status: Optional[str] = None
    assignees: Optional[List[int]] = None
    repeatable: Optional[bool] = None
    deadline: Optional[datetime] = None


class TestTaskResponse(TestTaskBase):
    """任务响应模型（含关联模板和分区信息）。"""
    id: int
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    template: Optional["TestTemplateResponse"] = None
    zone: Optional["ZoneResponse"] = None

    class Config:
        from_attributes = True
