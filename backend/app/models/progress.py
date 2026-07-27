# progress.py - CourseProgress model
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.user import User


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class CourseProgress(Base):
    __tablename__ = "course_progress"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    course_id = Column(String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    chapter_id = Column(String(36), ForeignKey("course_chapters.id", ondelete="SET NULL"), nullable=True, index=True)
    is_completed = Column(Boolean, default=False)
    progress_percent = Column(Float, default=0)
    last_position = Column(Float, default=0)
    last_played_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    course = relationship("Course", backref="progress", uselist=False)

    def __repr__(self):
        return f"<CourseProgress(id={self.id}, course_id={self.course_id}, chapter_id={self.chapter_id})>"
