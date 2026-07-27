# webdav_source.py - WebDAV 源模型
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Text
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class WebDAVSource(Base):
    """WebDAV / AList 视频源

    每个源会被 rclone mount 到 <ISCHOOL_VIDEO_DIR>/<name> 子目录，
    其下的视频文件通过 course_group 绑定后可扫描入库。
    """
    __tablename__ = "webdav_sources"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    # 别名，作为挂载子目录名。仅允许 [a-zA-Z0-9_-]，唯一
    name = Column(String(64), nullable=False, unique=True)
    # 展示名，可含中文
    display_name = Column(String(255), nullable=True)
    # WebDAV URL，如 http://host.docker.internal:5244/dav/
    url = Column(String(1024), nullable=False)
    # rclone webdav vendor：nextcloud / owncloud / sharepoint / other 等
    vendor = Column(String(32), default="other")
    # 认证：允许匿名（都为空）
    username = Column(String(255), nullable=True)
    # rclone obscure 后的字符串（非明文；也非强加密，但可交给 rclone 直接用）
    password_obscured = Column(String(512), nullable=True)
    # 是否只读挂载
    read_only = Column(Boolean, default=True)
    # 是否启用（下次启动是否自动挂载）
    is_enabled = Column(Boolean, default=True)
    # 上一次挂载失败的错误信息（成功时清空）
    last_mount_error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<WebDAVSource(id={self.id}, name={self.name}, url={self.url})>"
