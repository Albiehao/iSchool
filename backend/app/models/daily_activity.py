"""每日学习活动记录"""
import uuid
from datetime import datetime, timezone, date
from sqlalchemy import Column, String, Integer, Date, DateTime, ForeignKey, UniqueConstraint
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _today_utc() -> date:
    return datetime.now(timezone.utc).date()


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class DailyActivity(Base):
    """每日学习活动 - 用于热力图"""
    __tablename__ = "daily_activities"
    __table_args__ = (
        UniqueConstraint('user_id', 'date', name='uq_user_date_activity'),
    )

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False, default=_today_utc)
    minutes_watched = Column(Integer, nullable=False, default=0)
    focus_seconds = Column(Integer, nullable=False, default=0)
    courses_played = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<DailyActivity(user_id={self.user_id}, date={self.date}, minutes={self.minutes_watched})>"


class DailySubjectActivity(Base):
    """每日学科学习时长 - 用于学科分布统计"""
    __tablename__ = "daily_subject_activities"
    __table_args__ = (
        UniqueConstraint('user_id', 'subject_id', 'date', name='uq_user_subject_date'),
    )

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False, default=_today_utc)
    minutes_watched = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<DailySubjectActivity(user_id={self.user_id}, subject_id={self.subject_id}, date={self.date}, minutes={self.minutes_watched})>"
