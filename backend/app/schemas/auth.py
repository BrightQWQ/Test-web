from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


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
