from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import settings

# 创建异步数据库引擎（使用 aiosqlite 驱动）
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,   # 设为 True 可打印 SQL 语句（调试用）
    future=True,
)

# 异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# SQLAlchemy 声明式基类，所有 ORM 模型继承此类
Base = declarative_base()


async def get_db():
    """FastAPI Depends 依赖：提供数据库会话。

    使用方式：
        async def my_endpoint(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
