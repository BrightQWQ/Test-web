"""导出端点集成测试。

使用独立测试数据库，创建管理员用户、模板、任务和提交后，调用
/api/submissions/export/xlsx 与 /api/submissions/export/html 验证端点可用。
"""

import asyncio
import os
import sys
import time
from datetime import datetime, timezone

# 必须在导入 app 前设置测试数据库
TEST_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "test_export.db"))
os.environ.setdefault("DATABASE_URL", f"sqlite+aiosqlite:///{TEST_DB_PATH}")
os.environ.setdefault("BASE_URL", "http://localhost:5173")

# 把 backend 加入路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import engine, AsyncSessionLocal, Base
from app.core.security import create_access_token, get_password_hash
from app.main import app
from app.models.models import User, TestTemplate, TestTask, Submission


def _setup_database():
    """创建测试数据库表。"""
    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
    if os.path.exists(db_path):
        os.unlink(db_path)

    async def _create():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_create())


def _teardown_database():
    """清理测试数据库。"""
    asyncio.run(engine.dispose())
    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
    if os.path.exists(db_path):
        os.unlink(db_path)


async def _seed_data(session: AsyncSession) -> tuple[str, int]:
    """返回 (admin_token, task_id)。"""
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


def test_export_xlsx_endpoint():
    async def _run():
        async with AsyncSessionLocal() as session:
            token, task_id = await _seed_data(session)

        client = TestClient(app)
        response = client.get(
            f"/api/submissions/export/xlsx?task_id={task_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        assert len(response.content) > 0
        assert b"PK\x03\x04" == response.content[:4]

    asyncio.run(_run())


def test_export_html_endpoint():
    async def _run():
        async with AsyncSessionLocal() as session:
            token, task_id = await _seed_data(session)

        client = TestClient(app)
        response = client.get(
            f"/api/submissions/export/html?task_id={task_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        body = response.text
        assert "前置场景测试0602" in body
        assert "Lyria 生成提示词" in body
        assert "<video" in body

    asyncio.run(_run())


if __name__ == "__main__":
    _setup_database()
    try:
        test_export_xlsx_endpoint()
        test_export_html_endpoint()
        print("All endpoint integration tests passed.")
    finally:
        _teardown_database()
