"""ApiKey 外部 API 密钥模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class ApiKey(Base):
    """外部 API 密钥"""
    __tablename__ = "api_keys"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False, comment="密钥名称/用途")

    key_hash = Column(String(256), nullable=False, comment="API Key 的 SHA-256 哈希值")
    prefix = Column(String(20), nullable=False, comment="密钥前缀，用于显示识别")

    last_used_at = Column(DateTime, nullable=True, comment="最后使用时间")
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=_now_utc)

    def __repr__(self):
        return f"<ApiKey(id={self.id}, name={self.name}, active={self.is_active})>"
