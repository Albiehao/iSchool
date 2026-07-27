"""ReviewStat 复习统计模型"""
import uuid
from datetime import datetime, timezone, date
from sqlalchemy import Column, String, Integer, Float, Date, DateTime, ForeignKey, UniqueConstraint
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class ReviewStat(Base):
    """复习统计：每日单词/内容复习记录"""
    __tablename__ = "review_stats"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    new_words = Column(Integer, default=0, comment="背诵单词数")
    review_words = Column(Integer, default=0, comment="复习单词数")
    study_minutes = Column(Integer, default=0, comment="学习时长(分钟)")
    note = Column(String(500), nullable=True, comment="备注")
    efficiency = Column(Float, nullable=True, comment="效率指标")
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    __table_args__ = (
        UniqueConstraint('user_id', 'date', name='uq_user_review_date'),
    )

    def __repr__(self):
        return f"<ReviewStat(id={self.id}, date={self.date}, new_words={self.new_words})>"
