"""LocalStorage 模型 — 本地存储路径配置。通过别名(alias)统一编址。"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class LocalStorage(Base):
    """本地存储路径 — 对应一个物理盘/目录映射"""
    __tablename__ = "local_storage"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    alias = Column(String(64), nullable=False, unique=True, index=True)       # 编址别名, 如 "F", "data"
    path = Column(String(512), nullable=False)                                # 容器内真实路径, 如 /mnt/f
    description = Column(String(256), nullable=True)                          # 描述, 如 "F盘电影"
    is_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<LocalStorage(alias={self.alias}, path={self.path})>"
