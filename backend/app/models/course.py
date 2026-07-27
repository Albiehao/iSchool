"""course.py - Course model"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class Course(Base):
    """课程 —— 不再绑定单个视频文件，可聚合多个视频文件夹"""
    __tablename__ = "courses"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    name = Column(String(255), nullable=False)

    # 新字段
    description = Column(String(1000), nullable=True)
    subject_id = Column(String(36), ForeignKey("subjects.id"), nullable=True, index=True)
    category_id = Column(String(36), ForeignKey("course_categories.id"), nullable=True, index=True)
    cover_image = Column(String(1024), nullable=True)
    sort_order = Column(Integer, default=0)

    # 旧字段保留但变为可空（向后兼容，数据迁移到 chapters 表）
    file_path = Column(String(1024), nullable=True, unique=True)
    file_name = Column(String(255), nullable=True)
    duration = Column(Float, default=0)
    file_size = Column(Integer, default=0)
    thumbnail_path = Column(String(1024), nullable=True)
    folder_name = Column(String(255), nullable=True)
    source_type = Column(String(20), default="local")

    course_group_id = Column(String(36), ForeignKey("course_groups.id"), nullable=True)
    uploader_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)
    is_deleted = Column(Boolean, default=False)

    # 关系
    course_group = relationship("CourseGroup", back_populates="courses")
    uploader = relationship("User", lazy="joined")
    chapters = relationship("CourseChapter", back_populates="course", lazy="dynamic",
                            order_by="CourseChapter.sort_order")
    folders = relationship("CourseFolder", back_populates="course", lazy="dynamic",
                           order_by="CourseFolder.sort_order")
    subject = relationship("Subject", lazy="joined")
    category = relationship("CourseCategory", lazy="joined")

    def __repr__(self):
        return f"<Course(id={self.id}, name={self.name})>"
