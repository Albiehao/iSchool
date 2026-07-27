# course_group.py - CourseGroup model
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


from app.models.user import User


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class CourseGroup(Base):
    """课程组模型"""
    __tablename__ = "course_groups"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(String(500), nullable=True)
    folder_path = Column(String(1024), nullable=True)  # 可选，绑定的文件夹路径
    course_count = Column(Integer, default=0)  # 课程数量统计
    total_duration = Column(Float, default=0)  # 总时长（秒）
    sort_order = Column(Integer, default=0)  # 排序顺序
    is_active = Column(Boolean, default=True)  # 是否启用
    category_id = Column(String(36), ForeignKey("course_group_categories.id"), nullable=True, index=True)
    uploader_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    cover_image = Column(String(1024), nullable=True, comment="封面图片URL")
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    # 关系
    courses = relationship("Course", back_populates="course_group", lazy="dynamic")
    category = relationship("CourseGroupCategory", lazy="joined")
    uploader = relationship("User", lazy="joined")

    def __repr__(self):
        return f"<CourseGroup(id={self.id}, name={self.name}, folder={self.folder_path})>"
