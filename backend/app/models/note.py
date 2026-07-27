"""课程笔记模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Text, DateTime, ForeignKey, Index
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class CourseNote(Base):
    __tablename__ = "course_notes"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    course_id = Column(String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    chapter_id = Column(String(36), ForeignKey("course_chapters.id", ondelete="CASCADE"), nullable=True, comment="关联章节（视频）ID")
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(Float, nullable=False, comment="视频时间点（秒）")
    content = Column(Text, nullable=False)
    note_type = Column(String(20), default="note", comment="note 或 screenshot")
    screenshot_path = Column(String(1024), nullable=True)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    __table_args__ = (
        Index("ix_course_notes_chapter_id", "chapter_id"),
        Index("ix_course_notes_course_chapter", "course_id", "chapter_id"),
    )

    def __repr__(self):
        return f"<CourseNote(id={self.id}, chapter_id={self.chapter_id}, timestamp={self.timestamp})>"
