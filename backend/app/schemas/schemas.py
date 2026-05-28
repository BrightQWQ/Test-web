from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field


# ============= 用户相关 =============

class UserBase(BaseModel):
    """用户基础模型。"""
    email: EmailStr
    name: str
    role: str = "tester"


class UserCreate(UserBase):
    """创建用户请求模型（Admin 在人员管理中使用）。"""
    password: str = Field(..., min_length=6)


class UserResponse(UserBase):
    """用户响应模型（返回给前端）。"""
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ============= 认证相关 =============

class Token(BaseModel):
    """JWT Token 响应模型。"""
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    """登录请求模型。"""
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    """注册请求模型。"""
    email: EmailStr
    name: str
    password: str = Field(..., min_length=6)


# ============= 测试模板相关 =============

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


# ============= 分区相关 =============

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


# ============= 测试任务相关 =============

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
    template: Optional[TestTemplateResponse] = None
    zone: Optional[ZoneResponse] = None

    class Config:
        from_attributes = True


# ============= 提交记录相关 =============

class SubmissionBase(BaseModel):
    """提交记录基础模型。"""
    task_id: int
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
    user: Optional[UserResponse] = None
    files: List[SubmissionFileResponse] = []
    field_values: List[SubmissionFieldValueResponse] = []

    class Config:
        from_attributes = True


# ============= 文件上传相关 =============

class UploadResponse(BaseModel):
    """文件上传响应模型。"""
    url: str
    filename: str
    type: str


# ============= 数据统计相关 =============

class DashboardStats(BaseModel):
    """数据看板统计响应模型。"""
    total_tasks: int
    total_submissions: int
    total_templates: int
    recent_tasks: List[TestTaskResponse]
    recent_submissions: List[SubmissionResponse]
