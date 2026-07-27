"""插件数据契约（Data Contracts）

这些 Pydantic 模型定义了「插件」与「框架」之间交换数据的统一格式。
插件开发者只需按照这些模型返回数据，框架即可完成后续的持久化、
会话缓存、媒体拉取等通用工作。

术语约定：
- external_id: 三方系统里资源的原始 ID（课程/课时），用于去重与增量同步
- media_ref:   解析媒体地址所需的「引用信息」，内容完全由插件自定义，
               框架不解释它，只在调用 ``resolve_media`` 时原样回传给插件
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class PluginCategory(str, Enum):
    """插件分类：course=课程内容插件, data=数据输入插件"""

    COURSE = "course"
    DATA = "data"


class PluginCredentials(BaseModel):
    """登录凭据 —— 框架在调用 ``login`` 时传给插件。

    password 为明文（框架内部落库时会加密），插件用它去请求三方登录接口。
    config 里放插件在 metadata 中声明的额外配置字段（如验证码、机构编码等）。
    """

    username: Optional[str] = Field(None, description="账号")
    password: Optional[str] = Field(None, description="密码（明文，仅在内存中）")
    base_url: Optional[str] = Field(None, description="三方系统地址，可覆盖插件默认值")
    config: Dict[str, Any] = Field(default_factory=dict, description="插件自定义配置")


class AuthSession(BaseModel):
    """登录会话 —— ``login`` 的返回值，框架会缓存它并在过期前复用。

    - token/cookies/headers 三者按需填写：只要能让后续请求带上鉴权即可
    - expires_at 为 None 表示「不确定何时过期」，框架每次都会调用
      ``validate_session`` 判断是否需要重新登录
    - raw 用于存放插件私有的会话数据（会被序列化缓存），供后续步骤读取
    """

    token: Optional[str] = Field(None, description="访问令牌")
    cookies: Dict[str, str] = Field(default_factory=dict, description="需要携带的 Cookie")
    headers: Dict[str, str] = Field(default_factory=dict, description="需要携带的请求头")
    expires_at: Optional[datetime] = Field(None, description="会话过期时间（UTC）")
    raw: Dict[str, Any] = Field(default_factory=dict, description="插件私有会话数据")

    def is_expired(self, skew_seconds: int = 60) -> bool:
        """是否已过期（提前 skew_seconds 判定，避免临界失败）。"""
        if self.expires_at is None:
            return False
        now = datetime.now(timezone.utc)
        exp = self.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        return (exp.timestamp() - now.timestamp()) <= skew_seconds


class RemoteLesson(BaseModel):
    """远端课时（单个视频）。"""

    external_id: str = Field(..., description="三方系统中的课时 ID")
    title: str = Field(..., description="课时标题")
    order: int = Field(0, description="排序序号")
    duration: Optional[float] = Field(None, description="时长（秒），未知可为空")
    # 解析媒体地址所需的引用信息，内容由插件自定义（如 videoId、清晰度等）。
    # resolve_media 时框架会原样回传，框架不解释其内容。
    media_ref: Dict[str, Any] = Field(default_factory=dict, description="解析媒体所需的引用信息")
    extra: Dict[str, Any] = Field(default_factory=dict, description="插件自定义扩展字段")


class RemoteCourse(BaseModel):
    """远端课程（包含若干课时）。"""

    external_id: str = Field(..., description="三方系统中的课程 ID")
    title: str = Field(..., description="课程标题")
    description: Optional[str] = Field(None, description="课程简介")
    cover_url: Optional[str] = Field(None, description="封面图地址")
    lessons: List[RemoteLesson] = Field(default_factory=list, description="课时列表")
    extra: Dict[str, Any] = Field(default_factory=dict, description="插件自定义扩展字段")


class RemoteCatalog(BaseModel):
    """课程目录 —— ``fetch_catalog`` 的返回值。"""

    courses: List[RemoteCourse] = Field(default_factory=list, description="课程列表")

    @property
    def lesson_count(self) -> int:
        return sum(len(c.lessons) for c in self.courses)


class MediaSource(BaseModel):
    """可播放媒体地址 —— ``resolve_media`` 的返回值。

    kind 为 m3u8 时，框架的 ``fetch_playlist`` 可直接拉取 .m3u8 文本内容。
    headers 用于拉取媒体时携带的鉴权头（部分三方要求 Referer / token）。
    """

    kind: Literal["m3u8", "mp4", "other"] = Field("m3u8", description="媒体类型")
    url: str = Field(..., description="媒体地址（m3u8 / mp4 等）")
    headers: Dict[str, str] = Field(default_factory=dict, description="拉取媒体所需请求头")
    extra: Dict[str, Any] = Field(default_factory=dict, description="插件自定义扩展字段")


# ════════════════════════════════════════════════════════════════
#  数据插件契约（DataPlugin）
# ════════════════════════════════════════════════════════════════


class ExternalStudyRecord(BaseModel):
    """外部学习记录 —— `sync_study_data` 返回值中的单条记录。

    subject_name 用于匹配 iSchool 学科（通过 Subject.name），
    匹配失败时该记录不计入学科分布但会计入总时长。
    """

    study_date: date = Field(..., description="学习日期（UTC）")
    minutes_watched: int = Field(..., ge=0, description="学习时长（分钟）")
    subject_name: Optional[str] = Field(None, description="学科名称，用于匹配 iSchool 学科")
    course_name: Optional[str] = Field(None, description="课程名称（可选，用于日志/展示）")
    chapter_name: Optional[str] = Field(None, description="章节名称（可选）")
    external_user_id: Optional[str] = Field(None, description="外部系统用户 ID（可选）")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="插件自定义元数据")


class ExternalStudyData(BaseModel):
    """外部学习数据 —— ``DataPlugin.sync_study_data`` 的返回值。"""

    records: List[ExternalStudyRecord] = Field(default_factory=list, description="学习记录列表")
    data_date: date = Field(default_factory=date.today, description="数据所属日期")
    source: Optional[str] = Field(None, description="数据来源描述")
