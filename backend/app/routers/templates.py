from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_role
from app.models.models import TestTemplate
from app.schemas.schemas import TestTemplateCreate, TestTemplateUpdate, TestTemplateResponse
from app.services.audit_service import log_audit

router = APIRouter()


@router.get("", response_model=List[TestTemplateResponse])
async def list_templates(
    db: AsyncSession = Depends(get_db),
    current_user: TestTemplate = Depends(get_current_user),
):
    """获取全部测试模板列表。

    任意登录用户可访问，按创建时间倒序返回。
    """
    result = await db.execute(select(TestTemplate).order_by(desc(TestTemplate.created_at)))
    return result.scalars().all()


@router.post("", response_model=TestTemplateResponse)
async def create_template(
    payload: TestTemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: TestTemplate = Depends(require_role("admin")),
):
    """创建新的测试模板。

    仅 Admin 可调用。模板包含 schema（表单字段定义）和 ui_schema（渲染配置）。
    """
    template = TestTemplate(
        name=payload.name,
        description=payload.description,
        schema=payload.schema,
        ui_schema=payload.ui_schema,
        preset_media=payload.preset_media,
        created_by=current_user.id,
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template


@router.get("/{template_id}", response_model=TestTemplateResponse)
async def get_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: TestTemplate = Depends(get_current_user),
):
    """获取单个模板详情。"""
    result = await db.execute(select(TestTemplate).where(TestTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    return template


@router.put("/{template_id}", response_model=TestTemplateResponse)
async def update_template(
    template_id: int,
    payload: TestTemplateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: TestTemplate = Depends(require_role("admin")),
):
    """更新模板。

    仅 Admin 可调用。每次更新会自动递增 version 字段，用于版本追踪。
    """
    result = await db.execute(select(TestTemplate).where(TestTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")

    # 只更新提供的字段，未提供的不修改
    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(template, key, value)

    template.version += 1
    await db.commit()
    await db.refresh(template)
    return template


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: TestTemplate = Depends(require_role("admin")),
):
    """删除模板。仅 Admin 可调用。"""
    result = await db.execute(select(TestTemplate).where(TestTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")

    await log_audit(
        db,
        "delete_template",
        current_user.id,
        template_id=template.id,
        name=template.name,
        version=template.version,
    )

    await db.delete(template)
    await db.commit()
    return None
