"""插件异常体系

框架捕获这些异常并转换为对用户友好的错误信息；插件在遇到对应
情况时应抛出最贴切的子类，便于框架区分「凭据错误」与「网络错误」等。
"""
from __future__ import annotations


class PluginError(Exception):
    """所有插件相关错误的基类。"""


class PluginNotFoundError(PluginError):
    """按 key 找不到已注册的插件。"""


class PluginConfigError(PluginError):
    """插件配置/凭据不完整或非法。"""


class PluginAuthError(PluginError):
    """登录失败（账号密码错误、验证码错误、会话失效等）。"""


class CatalogFetchError(PluginError):
    """拉取或解析课程目录失败。"""


class MediaResolveError(PluginError):
    """解析媒体地址（m3u8 等）失败。"""


class DataSyncError(PluginError):
    """数据插件同步学习数据失败。"""
