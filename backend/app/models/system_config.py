# system_config.py - SystemConfig model
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class SystemConfig(Base):
    __tablename__ = "system_config"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    config_key = Column(String(100), nullable=False, unique=True)
    config_value = Column(String(1024), nullable=True)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<SystemConfig(key={self.config_key}, value={self.config_value})>"
