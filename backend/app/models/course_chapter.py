"""CourseChapter 课程章节/视频模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class CourseChapter(Base):
    """课程章节 —— 一个课程下的单个视频/课时"""
    __tablename__ = "course_chapters"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    course_id = Column(String(36), ForeignKey("courses.id"), nullable=False, index=True)
    folder_id = Column(String(36), ForeignKey("course_folders.id"), nullable=True)
    name = Column(String(255), nullable=False)
    file_path = Column(String(1024), nullable=False)
    file_name = Column(String(255), nullable=False)
    duration = Column(Float, default=0)
    file_size = Column(Integer, default=0)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now_utc)

    # 关系
    course = relationship("Course", back_populates="chapters")

    def __repr__(self):
        return f"<CourseChapter(id={self.id}, name={self.name}, course_id={self.course_id})>"
