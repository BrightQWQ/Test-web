from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models import now_utc


class User(Base):
    """用户表：存储所有系统用户的账号信息。

    role 字段区分三种角色：admin（管理员）、tester（测试员）、viewer（观察员）。
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="tester")
    created_at = Column(DateTime(timezone=True), default=now_utc)

    # 关联关系
    templates = relationship("TestTemplate", back_populates="creator", lazy="selectin")
    tasks = relationship("TestTask", back_populates="creator", lazy="selectin")
    submissions = relationship("Submission", back_populates="user", lazy="selectin")
    audit_logs = relationship("AuditLog", back_populates="user", lazy="selectin")
