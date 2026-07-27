"""每日单词背诵记录模型"""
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


class DailyVocabRecord(Base):
    """每日单词背诵记录"""

    __tablename__ = "daily_vocab_records"
    __table_args__ = (
        UniqueConstraint("user_id", "date", name="uq_user_date_vocab"),
    )

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    date = Column(Date, nullable=False, default=_today_utc)
    minutes = Column(Integer, nullable=False, default=0, comment="学习时长（分钟）")
    new_words = Column(Integer, nullable=False, default=0, comment="新学单词数")
    review_words = Column(Integer, nullable=False, default=0, comment="复习单词数")
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return (
            f"<DailyVocabRecord(user_id={self.user_id}, date={self.date}, "
            f"minutes={self.minutes}, new={self.new_words}, review={self.review_words})>"
        )
