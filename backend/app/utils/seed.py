import asyncio
import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.models import User

logger = logging.getLogger("seed")


async def seed_users(db: AsyncSession):
    result = await db.execute(select(User).where(User.email.in_(["admin@example.com", "tester@example.com", "viewer@example.com"])))
    if result.scalars().first():
        return

    admin = User(
        email="admin@example.com",
        name="管理员",
        password_hash=get_password_hash("admin123"),
        role="admin",
    )
    tester = User(
        email="tester@example.com",
        name="测试员",
        password_hash=get_password_hash("tester123"),
        role="tester",
    )
    viewer = User(
        email="viewer@example.com",
        name="观察员",
        password_hash=get_password_hash("viewer123"),
        role="viewer",
    )

    db.add_all([admin, tester, viewer])
    await db.commit()
    logger.info("Seed users created: admin@example.com / tester@example.com / viewer@example.com")


async def main():
    async with AsyncSessionLocal() as db:
        await seed_users(db)


if __name__ == "__main__":
    asyncio.run(main())
