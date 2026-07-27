"""iSchool 三方插件框架

对外统一入口：插件开发者只需从 ``app.plugins`` 导入所需符号。

CoursePlugin 流程：
    账号密码 --login--> AuthSession(token)
             --fetch_catalog--> RemoteCatalog(课程/课时 JSON)
             --resolve_media--> MediaSource(m3u8 请求)
             --fetch_playlist--> m3u 文本

DataPlugin 流程：
    账号密码 --login--> AuthSession(token)
             --sync_study_data--> ExternalStudyData(学习记录)
"""
from .base import BasePlugin, ConfigField, CoursePlugin, DataPlugin, PluginMetadata
from .context import PluginContext
from .contracts import (
    AuthSession,
    ExternalStudyData,
    ExternalStudyRecord,
    MediaSource,
    PluginCategory,
    PluginCredentials,
    RemoteCatalog,
    RemoteCourse,
    RemoteLesson,
)
from .exceptions import (
    CatalogFetchError,
    DataSyncError,
    MediaResolveError,
    PluginAuthError,
    PluginConfigError,
    PluginError,
    PluginNotFoundError,
)
from .registry import (
    discover_builtin,
    get_plugin,
    get_plugin_class,
    has_plugin,
    list_by_category,
    list_metadata,
    register,
    register_plugin,
)

__all__ = [
    # 基类 / 规范
    "BasePlugin",
    "CoursePlugin",
    "DataPlugin",
    "PluginMetadata",
    "ConfigField",
    # 上下文
    "PluginContext",
    # 数据契约
    "PluginCredentials",
    "AuthSession",
    "RemoteCatalog",
    "RemoteCourse",
    "RemoteLesson",
    "MediaSource",
    "ExternalStudyRecord",
    "ExternalStudyData",
    "PluginCategory",
    # 注册
    "register",
    "register_plugin",
    "get_plugin",
    "get_plugin_class",
    "has_plugin",
    "list_metadata",
    "list_by_category",
    "discover_builtin",
    # 异常
    "PluginError",
    "PluginNotFoundError",
    "PluginConfigError",
    "PluginAuthError",
    "CatalogFetchError",
    "MediaResolveError",
    "DataSyncError",
]
