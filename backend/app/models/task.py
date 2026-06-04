from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models import now_utc


class TestTask(Base):
    """测试任务表：一次测试活动的实例。

    关联一个模板，记录发布状态、指派范围、是否可重复提交、截止时间等。
    """
    __tablename__ = "test_tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    template_id = Column(Integer, ForeignKey("test_templates.id"), nullable=False)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=True)
    status = Column(String(50), nullable=False, default="draft")  # draft / published / closed
    assignees = Column(JSON, nullable=False, default=list)  # 指派的用户 ID 列表，空数组表示全员
    repeatable = Column(Boolean, nullable=False, default=False)  # 是否允许多次提交
    deadline = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=now_utc)
    updated_at = Column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    template = relationship("TestTemplate", back_populates="tasks")
    zone = relationship("Zone", back_populates="tasks")
    creator = relationship("User", back_populates="tasks")
    submissions = relationship("Submission", back_populates="task", lazy="selectin")
