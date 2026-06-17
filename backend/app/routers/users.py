from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_password_hash
from app.dependencies.auth import require_role, get_current_user
from app.models.models import User
from app.schemas.schemas import UserCreate, UserResponse
from app.services.audit_service import log_audit

router = APIRouter()


def require_super_admin(current_user: User = Depends(get_current_user)) -> User:
    """超级管理员权限校验依赖。

    仅允许 ID 为 1 的用户（筱绯QWQ）执行删除操作，硬编码保护。
    """
    if current_user.id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only super admin can perform this action",
        )
    return current_user


@router.get("", response_model=list[UserResponse])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """列出全部用户。

    仅 Admin 可访问，按创建时间倒序返回用户列表。
    """
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """创建新用户。

    Admin 可在人员管理页面创建测试员/观察员/管理员账号。
    若邮箱已存在则返回 400 错误。
    """
    result = await db.execute(select(User).where(User.email == payload.email))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    user = User(
        email=payload.email,
        name=payload.name,
        password_hash=get_password_hash(payload.password),
        role=payload.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    """删除用户。

    仅超级管理员可调用，且不能删除自己。
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete yourself")

    await log_audit(
        db,
        "delete_user",
        current_user.id,
        user_id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
    )

    await db.delete(user)
    await db.commit()
    return None
