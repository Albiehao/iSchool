"""系统日志模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Text, DateTime, JSON
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class SystemLog(Base):
    """系统日志"""
    __tablename__ = "system_logs"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    level = Column(String(16), nullable=False, default="INFO", index=True)       # DEBUG / INFO / WARNING / ERROR
    category = Column(String(32), nullable=False, default="SYSTEM", index=True)  # DATABASE / AUTH / USER_ACTION / SYSTEM / SCAN
    message = Column(Text, nullable=False)
    detail = Column(JSON, nullable=True)
    user_id = Column(String(36), nullable=True, index=True)
    created_at = Column(DateTime, default=_now_utc, index=True)

    def __repr__(self):
        return f"<SystemLog(level={self.level}, category={self.category}, msg={self.message[:30]})>"
