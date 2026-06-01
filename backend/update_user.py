import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.models import User


async def update_user():
    async with AsyncSessionLocal() as db:
        # 查找 ID=4 的用户（筱绯QWQ）
        result = await db.execute(select(User).where(User.id == 4))
        user = result.scalar_one_or_none()

        if not user:
            print("用户 ID=4 不存在")
            return

        print(f"找到用户: {user.name} (ID={user.id}), 当前邮箱: {user.email}")

        user.email = "2783152196@qq.com"
        user.password_hash = get_password_hash("mf200221")

        await db.commit()
        print(f"已更新: 邮箱={user.email}, 密码已重置")


if __name__ == "__main__":
    asyncio.run(update_user())
