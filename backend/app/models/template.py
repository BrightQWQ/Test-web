from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models import now_utc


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
