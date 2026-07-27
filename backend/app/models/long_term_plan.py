"""LongTermPlan 长期规划模型（甘特图）"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Date, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class LongTermPlan(Base):
    """长期规划-甘特图：里程碑式学习计划"""
    __tablename__ = "long_term_plans"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    milestone = Column(String(255), nullable=False, comment="里程碑名称")
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    start_date = Column(Date, nullable=True, comment="开始日期")
    end_date = Column(Date, nullable=True, comment="结束日期")
    status = Column(String(16), default="未开始", comment="未开始/进行中/已完成")
    priority = Column(String(16), default="中", comment="高/中/低")
    note = Column(Text, nullable=True, comment="备注")
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    subject = relationship("Subject", lazy="joined")

    def __repr__(self):
        return f"<LongTermPlan(id={self.id}, milestone={self.milestone})>"
