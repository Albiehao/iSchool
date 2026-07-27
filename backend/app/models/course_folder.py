"""CourseFolder 课程文件夹关联模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class CourseFolder(Base):
    """课程与视频文件夹的关联表 —— 一个课程可以聚合多个文件夹"""
    __tablename__ = "course_folders"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    course_id = Column(String(36), ForeignKey("courses.id"), nullable=False, index=True)
    folder_path = Column(String(1024), nullable=False)
    label = Column(String(255), nullable=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now_utc)

    # 关系
    course = relationship("Course", back_populates="folders")

    def __repr__(self):
        return f"<CourseFolder(id={self.id}, course_id={self.course_id}, path={self.folder_path})>"
