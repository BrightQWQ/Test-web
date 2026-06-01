from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base


def now_utc():
    """返回当前 UTC 时间。"""
    return datetime.now(timezone.utc)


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


class TestTemplate(Base):
    """测试模板表：存储表单模板的结构和渲染配置。

    schema 字段存 JSON 格式的表单字段定义，ui_schema 存渲染方式配置。
    支持版本管理，每次修改后 version 自动递增。
    """
    __tablename__ = "test_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    schema = Column(JSON, nullable=False, default=dict)
    ui_schema = Column(JSON, nullable=True)
    preset_media = Column(JSON, nullable=True)  # 预置媒体文件信息
    version = Column(Integer, nullable=False, default=1)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=now_utc)
    updated_at = Column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    creator = relationship("User", back_populates="templates")
    tasks = relationship("TestTask", back_populates="template", lazy="selectin")


class Zone(Base):
    """分区表：对测试任务进行分组管理。"""
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)
    updated_at = Column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    tasks = relationship("TestTask", back_populates="zone", lazy="selectin")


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


class AuditLog(Base):
    """审计日志表：记录关键操作（预留）。"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(255), nullable=False)
    details = Column(JSON, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)

    user = relationship("User", back_populates="audit_logs")
