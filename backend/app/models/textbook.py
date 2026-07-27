"""Textbook 书本模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class Textbook(Base):
    """参考教材"""
    __tablename__ = "textbooks"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher = Column(String(255), nullable=True, comment="授课老师")
    book_name = Column(String(255), nullable=False, comment="书名")
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    note = Column(Text, nullable=True, comment="备注")
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    subject = relationship("Subject", lazy="joined")

    def __repr__(self):
        return f"<Textbook(id={self.id}, book_name={self.book_name})>"
