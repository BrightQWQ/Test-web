"""导出端点集成测试夹具。

为每个测试用例准备独立的 test_export.db + 全新 FastAPI app 状态，
确保用例间相互隔离。fixture 走 function scope，db 文件用完即删。
"""

import asyncio
import os
import sys
import time

# 必须在导入 app 前设置测试数据库，避免污染开发用的 dev.db
TEST_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "test_export.db"))
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB_PATH}"
os.environ.setdefault("BASE_URL", "http://localhost:5173")

# conftest 已经把 backend 加入了 sys.path
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

import pytest  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import engine, AsyncSessionLocal, Base  # noqa: E402
from app.core.security import create_access_token, get_password_hash  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import User, TestTemplate, TestTask, Submission  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def db_setup():
    """每个测试用例：建表 → yield → 关闭 engine 并删除 db 文件。"""
    if os.path.exists(TEST_DB_PATH):
        os.unlink(TEST_DB_PATH)

    asyncio.run(_create_tables())

    yield

    asyncio.run(engine.dispose())
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)


async def _create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@pytest.fixture
def seeded_client(db_setup):
    """种子数据 + 返回 (client, admin_token, task_id)。"""
    token, task_id = asyncio.run(_seed_data())
    client = TestClient(app)
    return client, token, task_id


async def _seed_data() -> tuple[str, int]:
    """返回 (admin_token, task_id)。"""
    async with AsyncSessionLocal() as session:
        suffix = str(int(time.time() * 1000))
        admin = User(
            name="测试管理员",
            email=f"admin{suffix}@test.com",
            password_hash=get_password_hash("testpass"),
            role="admin",
        )
        session.add(admin)
        await session.flush()

        template = TestTemplate(
            name="前置场景测试",
            schema=[
                {"id": "f1", "key": "field_1_prompt", "label": "Lyria 生成提示词", "type": "textarea"},
                {"id": "f2", "key": "field_2", "label": "综合评分(1-5)", "type": "rating"},
                {"id": "f3", "key": "field_4", "label": "剪辑输出视频", "type": "video_editor"},
            ],
            created_by=admin.id,
        )
        session.add(template)
        await session.flush()

        from datetime import datetime, timezone
        task = TestTask(
            title="前置场景测试0602",
            template_id=template.id,
            created_by=admin.id,
        )
        session.add(task)
        await session.flush()

        submission = Submission(
            task_id=task.id,
            user_id=admin.id,
            data={
                "field_1_prompt": "一段轻快的夏日音乐",
                "field_2": 4,
                "field_4": {
                    "video": {"url": "/uploads/results/video/default/1/edited.mp4", "type": "video/mp4"},
                    "segments": [{"start": 0, "end": 15}],
                },
            },
            status="submitted",
            created_at=datetime.now(timezone.utc),
        )
        session.add(submission)
        await session.commit()

        token = create_access_token({"sub": str(admin.id)})
        return token, task.id
