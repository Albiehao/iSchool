"""PluginBinding —— 一个「已绑定的三方网课账号」实例

一条记录 = 用户在某个插件(plugin_key)下配置的一份账号绑定。框架用它来：
- 存储加密后的账号密码与自定义配置
- 缓存登录会话(session)，在过期前复用，避免每次都重新登录
- 记录最近同步时间与最近错误，便于排查
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, String, Text

from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class PluginBinding(Base):
    """三方网课账号绑定。"""

    __tablename__ = "plugin_bindings"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    # 对应已注册插件的唯一 key（app.plugins 里的 metadata.key）
    plugin_key = Column(String(64), nullable=False, index=True)
    # 用户给这份绑定起的展示名
    display_name = Column(String(255), nullable=True)
    # 三方系统地址（可覆盖插件默认 base_url）
    base_url = Column(String(1024), nullable=True)
    # 账号 / 加密后的密码
    username = Column(String(255), nullable=True)
    password_encrypted = Column(Text, nullable=True)
    # 插件自定义配置（JSON 字符串）
    config_json = Column(Text, nullable=True)
    # 缓存的登录会话（AuthSession 的 JSON 序列化）
    session_cache = Column(Text, nullable=True)
    session_expires_at = Column(DateTime, nullable=True)
    # 是否启用
    is_enabled = Column(Boolean, default=True)
    # 最近一次操作错误信息（成功时清空）
    last_error = Column(Text, nullable=True)
    # 最近一次成功同步课程目录的时间
    last_sync_at = Column(DateTime, nullable=True)
    # 缓存的课程目录JSON（用于虚拟文件夹浏览）
    catalog_cache = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<PluginBinding(id={self.id}, plugin={self.plugin_key}, user={self.username})>"
