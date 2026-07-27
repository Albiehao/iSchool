"""移动端专注记录的幂等同步凭证。"""
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint

from app.core.database import Base


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class MobileFocusSync(Base):
    """记录已接收的客户端计时，防止离线重试造成重复累计。"""

    __tablename__ = "mobile_focus_syncs"
    __table_args__ = (
        UniqueConstraint("user_id", "client_record_id", name="uq_mobile_focus_user_record"),
    )

    id = Column(String(36), primary_key=True)
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    client_record_id = Column(String(64), nullable=False)
    subject_id = Column(
        String(36),
        ForeignKey("subjects.id", ondelete="SET NULL"),
        nullable=True,
    )
    focus_seconds = Column(Integer, nullable=False)
    study_date = Column(String(10), nullable=False)
    synced_at = Column(DateTime, nullable=False, default=_now_utc)
