from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ZoneBase(BaseModel):
    """分区基础模型。"""
    name: str
    description: Optional[str] = None


class ZoneCreate(ZoneBase):
    """创建分区请求模型。"""
    pass


class ZoneUpdate(BaseModel):
    """更新分区请求模型。"""
    name: Optional[str] = None
    description: Optional[str] = None


class ZoneResponse(ZoneBase):
    """分区响应模型。"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
