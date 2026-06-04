from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models import now_utc


class Submission(Base):
    """提交记录表：测试员对任务的测试结果。

    data 字段存 JSON 格式的动态表单数据，status 区分 draft（草稿）和 submitted（已提交）。
    """
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("test_tasks.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    data = Column(JSON, nullable=False, default=dict)
    status = Column(String(50), nullable=False, default="draft")
    created_at = Column(DateTime(timezone=True), default=now_utc)
    updated_at = Column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    task = relationship("TestTask", back_populates="submissions")
    user = relationship("User", back_populates="submissions")
    files = relationship("SubmissionFile", back_populates="submission", lazy="selectin", cascade="all, delete-orphan")
    field_values = relationship("SubmissionFieldValue", back_populates="submission", lazy="selectin", cascade="all, delete-orphan")


class SubmissionFile(Base):
    """提交附件表：与 Submission 关联的上传文件。"""
    __tablename__ = "submission_files"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("submissions.id"), nullable=False)
    url = Column(String(512), nullable=False)  # 文件访问路径，如 /uploads/xxx.mp4
    type = Column(String(100), nullable=False)  # MIME 类型
    filename = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)

    submission = relationship("Submission", back_populates="files")


class SubmissionFieldValue(Base):
    """提交字段值表：以表格形式存储每个表单字段的值。

    将 submissions.data JSON 中的文本字段拆分为独立的行记录，
    方便查询和导出。
    """
    __tablename__ = "submission_field_values"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("submissions.id"), nullable=False)
    field_key = Column(String(255), nullable=False)  # 字段标识，如 field_1
    field_label = Column(String(255), nullable=True)  # 字段显示名称
    field_type = Column(String(50), nullable=False)  # 字段类型：text, textarea, chat, qwen, lyria 等
    field_value = Column(Text, nullable=True)  # 字段值（文本内容）
    created_at = Column(DateTime(timezone=True), default=now_utc)

    submission = relationship("Submission", back_populates="field_values")
