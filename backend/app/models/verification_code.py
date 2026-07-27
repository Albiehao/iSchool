"""邮箱验证码模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class EmailVerificationCode(Base):
    """邮箱验证码"""
    __tablename__ = "email_verification_codes"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    email = Column(String(255), nullable=False, index=True)
    code = Column(String(6), nullable=False)
    purpose = Column(String(32), nullable=False, default="register", index=True)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_now_utc)

    def __repr__(self):
        return f"<EmailVerificationCode(email={self.email}, code={self.code}, used={self.used})>"
