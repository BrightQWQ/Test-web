from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field


# ============= User =============
class UserBase(BaseModel):
    email: EmailStr
    name: str
    role: str = "tester"


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ============= Auth =============
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    name: str
    password: str = Field(..., min_length=6)


# ============= TestTemplate =============
class TestTemplateBase(BaseModel):
    name: str
    description: Optional[str] = None
    schema: Any
    ui_schema: Optional[Any] = None
    preset_media: Optional[Any] = None


class TestTemplateCreate(TestTemplateBase):
    pass


class TestTemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    schema: Optional[Any] = None
    ui_schema: Optional[Any] = None
    preset_media: Optional[Any] = None


class TestTemplateResponse(TestTemplateBase):
    id: int
    version: int
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============= TestTask =============
class TestTaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    template_id: int
    status: str = "draft"
    assignees: List[int] = []
    repeatable: bool = False
    deadline: Optional[datetime] = None


class TestTaskCreate(TestTaskBase):
    pass


class TestTaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    assignees: Optional[List[int]] = None
    repeatable: Optional[bool] = None
    deadline: Optional[datetime] = None


class TestTaskResponse(TestTaskBase):
    id: int
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    template: Optional[TestTemplateResponse] = None

    class Config:
        from_attributes = True


# ============= Submission =============
class SubmissionBase(BaseModel):
    task_id: int
    data: Dict[str, Any] = {}
    status: str = "draft"


class SubmissionCreate(SubmissionBase):
    pass


class SubmissionUpdate(BaseModel):
    data: Optional[Dict[str, Any]] = None
    status: Optional[str] = None


class SubmissionFileResponse(BaseModel):
    id: int
    url: str
    type: str
    filename: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SubmissionResponse(SubmissionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    user: Optional[UserResponse] = None
    files: List[SubmissionFileResponse] = []

    class Config:
        from_attributes = True


# ============= Upload =============
class UploadResponse(BaseModel):
    url: str
    filename: str
    type: str


# ============= Stats =============
class DashboardStats(BaseModel):
    total_tasks: int
    total_submissions: int
    total_templates: int
    recent_tasks: List[TestTaskResponse]
    recent_submissions: List[SubmissionResponse]
