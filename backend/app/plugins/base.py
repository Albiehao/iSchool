"""插件基类与元数据规范（CoursePlugin / DataPlugin）

每个三方插件都必须继承 :class:`CoursePlugin` 或 :class:`DataPlugin` 并声明
``metadata``，然后实现对应的核心方法。

框架与插件的边界：
- 框架负责：凭据加密存储、会话缓存与自动重登、HTTP 客户端、错误归一化、
  持久化、对外 API、前端动态表单渲染
- 插件负责：具体业务逻辑（登录、拉取数据、解析）
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, ClassVar, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from .context import PluginContext
from .contracts import (
    AuthSession,
    ExternalStudyData,
    MediaSource,
    PluginCategory,
    PluginCredentials,
    RemoteCatalog,
    RemoteLesson,
)

FieldType = Literal["text", "password", "url", "number", "boolean", "select"]


class ConfigField(BaseModel):
    """插件配置项声明 —— 前端据此动态渲染绑定表单。

    账号(username)与密码(password)是框架内建字段，无需在此声明；
    这里只声明「除账号密码之外」的额外字段，例如机构编码、验证码开关等。
    """

    key: str = Field(..., description="字段键名，最终出现在 credentials.config 中")
    label: str = Field(..., description="表单显示名")
    type: FieldType = Field("text", description="字段类型，决定前端控件")
    required: bool = Field(True, description="是否必填")
    default: Any = Field(None, description="默认值")
    placeholder: Optional[str] = Field(None, description="输入占位提示")
    help_text: Optional[str] = Field(None, description="字段说明")
    options: Optional[List[Dict[str, Any]]] = Field(
        None, description="select 类型的可选项：[{label, value}]"
    )


class PluginMetadata(BaseModel):
    """插件元数据 —— 用于展示、注册与前端渲染。"""

    key: str = Field(..., description="全局唯一标识，仅 [a-z0-9_]，如 'demo_lms'")
    name: str = Field(..., description="展示名")
    version: str = Field("1.0.0", description="插件版本")
    author: Optional[str] = Field(None, description="作者")
    description: Optional[str] = Field(None, description="插件简介")
    homepage: Optional[str] = Field(None, description="主页/文档地址")
    # 插件 logo（建议 64x64 以上的方形图标，用于前端展示）
    logo_url: Optional[str] = Field(None, description="插件logo地址，不提供则使用默认图标")
    # 是否需要账号密码（极少数匿名源可置 False）
    requires_credentials: bool = Field(True, description="是否需要账号密码")
    # 默认三方系统地址；若为空则要求用户在绑定时填写 base_url
    default_base_url: Optional[str] = Field(None, description="默认三方系统地址")
    # 额外配置字段声明
    config_fields: List[ConfigField] = Field(default_factory=list, description="额外配置字段")
    # 插件分类
    category: PluginCategory = Field(PluginCategory.COURSE, description="插件类型：course=课程, data=数据")


class BasePlugin(ABC):
    """所有插件类型的基类，定义共享生命周期。

    子类必须：
      1. 定义类属性 ``metadata: PluginMetadata``
      2. 实现 ``login``
      3. 用 ``@register_plugin`` 装饰（或手动 register）完成注册

    插件实例应保持「无状态」：所有请求所需的凭据/会话都通过方法参数传入，
    不要把 token 存到 self 上（框架会缓存会话并复用）。
    """

    #: 每个子类必须覆盖为自己的 PluginMetadata
    metadata: ClassVar[PluginMetadata]

    # ── 生命周期钩子（可选重写） ──────────────────────────────
    def setup(self, ctx: PluginContext) -> None:
        """每次操作前调用，可用于预热（如获取公钥、csrf token）。默认空实现。"""

    def teardown(self, ctx: PluginContext) -> None:
        """每次操作后调用，用于清理。默认空实现。"""

    # ── 核心流程（必须实现） ─────────────────────────────────
    @abstractmethod
    def login(self, ctx: PluginContext, credentials: PluginCredentials) -> AuthSession:
        """用账号密码登录，返回带 token/cookie 的会话。

        失败请抛出 :class:`PluginAuthError`。
        """

    # ── 可选重写：会话校验 ───────────────────────────────────
    def validate_session(self, ctx: PluginContext, session: AuthSession) -> bool:
        """判断缓存会话是否仍然可用。默认只看 expires_at。

        若三方无明确过期时间，可重写此方法做一次轻量探测请求。
        """
        return not session.is_expired()


class CoursePlugin(BasePlugin):
    """三方网课插件基类。

    子类必须：
      1. 定义类属性 ``metadata: PluginMetadata``（category 默认为 COURSE）
      2. 实现 ``login`` / ``fetch_catalog`` / ``resolve_media``
      3. 用 ``@register_plugin`` 装饰完成注册
    """

    @abstractmethod
    def fetch_catalog(self, ctx: PluginContext, session: AuthSession) -> RemoteCatalog:
        """拉取网课 JSON 并解析为统一课程目录。

        失败请抛出 :class:`CatalogFetchError`。
        """

    @abstractmethod
    def resolve_media(
        self, ctx: PluginContext, session: AuthSession, lesson: RemoteLesson
    ) -> MediaSource:
        """解析单个课时，返回 m3u8/mp4 地址。

        入参 ``lesson`` 通常来自 ``fetch_catalog`` 的结果，插件可读取
        ``lesson.media_ref`` 拿到解析所需的引用信息。失败抛出
        :class:`MediaResolveError`。
        """

    # ── 默认实现：发送请求获取 m3u 文本 ──────────────────────
    def fetch_playlist(self, ctx: PluginContext, media: MediaSource) -> str:
        """发送请求获取 m3u(8) 文本内容。

        默认实现直接 GET ``media.url`` 并带上 ``media.headers``。
        若三方需要特殊签名/解密，可重写此方法。
        """
        resp = ctx.get(media.url, headers=media.headers or None)
        resp.raise_for_status()
        return resp.text


class DataPlugin(BasePlugin):
    """数据输入插件基类。

    子类必须：
      1. 定义类属性 ``metadata: PluginMetadata``（category 必须设为 DATA）
      2. 实现 ``login`` / ``sync_study_data``
      3. 用 ``@register_plugin`` 装饰完成注册

    用于将外部系统的学习统计数据同步到 iSchool 中。
    """

    @abstractmethod
    def sync_study_data(
        self,
        ctx: PluginContext,
        session: AuthSession,
        since: Optional[datetime] = None,
    ) -> ExternalStudyData:
        """拉取外部学习统计数据。

        Args:
            since: 可选，只同步此时间之后的数据（增量同步）。

        Returns:
            外部学习数据记录列表。

        失败请抛出 :class:`DataSyncError`。
        """
