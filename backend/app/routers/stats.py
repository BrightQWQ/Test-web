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
    - total_tasks/total_submissions/total_templates：原始计数（草稿也计入）。
    - published_tasks：已发布任务数（完成率分母）。
    - completed_tasks：被至少一个测试员提交过的已发布任务数（完成率分子）。
    供 Admin 和 Viewer 的首页数据看板调用。
    """
    total_tasks = await db.scalar(select(func.count()).select_from(TestTask))
    total_submissions = await db.scalar(select(func.count()).select_from(Submission))
    total_templates = await db.scalar(select(func.count()).select_from(TestTemplate))

    # 完成率：分母为 published 任务数；分子为有 submitted 提交的 distinct task_id 数。
    # 注意 submitted 计数不包含草稿，避免单任务多次提交导致完成率 >100%。
    published_tasks = await db.scalar(
        select(func.count()).select_from(TestTask).where(TestTask.status == "published")
    )
    completed_tasks = await db.scalar(
        select(func.count(func.distinct(Submission.task_id)))
        .select_from(Submission)
        .where(Submission.status == "submitted")
    )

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
        published_tasks=published_tasks or 0,
        completed_tasks=completed_tasks or 0,
        recent_tasks=[TestTaskResponse.model_validate(t) for t in recent_tasks],
        recent_submissions=[SubmissionResponse.model_validate(s) for s in recent_submissions],
    )
