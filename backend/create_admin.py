import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.models import User


async def create_super_admin():
    async with AsyncSessionLocal() as db:
        # 检查是否已存在
        result = await db.execute(select(User).where(User.email == "2783152196@qq.com"))
        existing = result.scalar_one_or_none()

        if existing:
            print(f"用户已存在: {existing.name} (ID={existing.id})")
            print("更新密码和角色...")
            existing.password_hash = get_password_hash("mf200221")
            existing.role = "admin"
            await db.commit()
            print("更新完成")
            return

        # 创建新用户
        user = User(
            email="2783152196@qq.com",
            name="筱绯QWQ",
            password_hash=get_password_hash("mf200221"),
            role="admin",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        print(f"超级管理员创建成功: {user.name} (ID={user.id})")


if __name__ == "__main__":
    asyncio.run(create_super_admin())
