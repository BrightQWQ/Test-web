from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel


class SubmissionBase(BaseModel):
    """提交记录基础模型。"""
    task_id: Optional[int] = None
    data: Dict[str, Any] = {}
    status: str = "draft"


class SubmissionCreate(SubmissionBase):
    """创建提交请求模型。"""
    pass


class SubmissionUpdate(BaseModel):
    """更新提交请求模型。"""
    data: Optional[Dict[str, Any]] = None
    status: Optional[str] = None


class SubmissionFileResponse(BaseModel):
    """提交附件响应模型。"""
    id: int
    url: str
    type: str
    filename: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SubmissionFieldValueResponse(BaseModel):
    """提交字段值响应模型。"""
    id: int
    submission_id: int
    field_key: str
    field_label: Optional[str] = None
    field_type: str
    field_value: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SubmissionResponse(SubmissionBase):
    """提交记录响应模型（含用户、附件和字段值信息）。"""
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    user: Optional["UserResponse"] = None
    files: List[SubmissionFileResponse] = []
    field_values: List[SubmissionFieldValueResponse] = []

    class Config:
        from_attributes = True
