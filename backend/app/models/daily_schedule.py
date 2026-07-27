"""DailySchedule 作息表模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Text
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class DailySchedule(Base):
    """作息表：时间段与事项"""
    __tablename__ = "daily_schedules"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    time_slot = Column(String(32), nullable=False, comment="时间段 如 07:00-07:20")
    activity = Column(String(255), nullable=False, comment="事项")
    duration_hours = Column(Float, default=0, comment="时长(小时)")
    note = Column(Text, nullable=True, comment="备注")
    tag = Column(String(64), nullable=True, comment="标签")
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<DailySchedule(id={self.id}, time_slot={self.time_slot}, activity={self.activity})>"
