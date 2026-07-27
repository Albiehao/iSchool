"""User 模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Text
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """系统用户 - 支持多用户 + 管理员角色"""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    username = Column(String(64), nullable=False, unique=True, index=True)
    password_hash = Column(String(256), nullable=False)
    display_name = Column(String(128), nullable=True)
    avatar_url = Column(String(1024), nullable=True, comment="头像URL")
    email = Column(String(255), nullable=True)
    email_verified = Column(Boolean, default=False)
    role = Column(String(16), nullable=False, default="user")  # "admin" | "user"
    is_active = Column(Boolean, default=True)
    gaze_calibration = Column(Text, nullable=True, comment="目光校准数据(JSON)")
    totp_secret_encrypted = Column(Text, nullable=True, comment="加密的 TOTP 密钥")
    totp_enabled = Column(Boolean, default=False, nullable=False)
    totp_recovery_codes = Column(Text, nullable=True, comment="一次性恢复码哈希(JSON)")
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, role={self.role})>"
