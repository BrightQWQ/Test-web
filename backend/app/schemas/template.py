from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


class TestTemplateBase(BaseModel):
    """模板基础模型。"""
    name: str
    description: Optional[str] = None
    schema: Any  # JSON 格式的表单字段定义
    ui_schema: Optional[Any] = None
    preset_media: Optional[Any] = None


class TestTemplateCreate(TestTemplateBase):
    """创建模板请求模型。"""
    pass


class TestTemplateUpdate(BaseModel):
    """更新模板请求模型（所有字段可选，支持部分更新）。"""
    name: Optional[str] = None
    description: Optional[str] = None
    schema: Optional[Any] = None
    ui_schema: Optional[Any] = None
    preset_media: Optional[Any] = None


class TestTemplateResponse(TestTemplateBase):
    """模板响应模型。"""
    id: int
    version: int
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
