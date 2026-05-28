from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.models import TestTask, Submission, TestTemplate
from app.schemas.schemas import DashboardStats, TestTaskResponse, SubmissionResponse

router = APIRouter()


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """获取数据看板统计信息。

    返回任务总数、提交总数、模板总数，以及最近 5 条任务和提交记录。
    供 Admin 和 Viewer 的首页数据看板调用。
    """
    total_tasks = await db.scalar(select(func.count()).select_from(TestTask))
    total_submissions = await db.scalar(select(func.count()).select_from(Submission))
    total_templates = await db.scalar(select(func.count()).select_from(TestTemplate))

    recent_tasks_result = await db.execute(
        select(TestTask)
        .options(selectinload(TestTask.template), selectinload(TestTask.zone))
        .order_by(desc(TestTask.created_at))
        .limit(5)
    )
    recent_tasks = recent_tasks_result.scalars().all()

    recent_subs_result = await db.execute(
        select(Submission)
        .options(selectinload(Submission.user), selectinload(Submission.files), selectinload(Submission.field_values))
        .order_by(desc(Submission.created_at))
        .limit(5)
    )
    recent_submissions = recent_subs_result.scalars().all()

    return DashboardStats(
        total_tasks=total_tasks or 0,
        total_submissions=total_submissions or 0,
        total_templates=total_templates or 0,
        recent_tasks=[TestTaskResponse.model_validate(t) for t in recent_tasks],
        recent_submissions=[SubmissionResponse.model_validate(s) for s in recent_submissions],
    )
