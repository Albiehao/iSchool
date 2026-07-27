"""插件相关 Pydantic Schemas"""
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# ── 插件元数据（对外暴露给前端渲染表单） ──────────────────────
class ConfigFieldSchema(BaseModel):
    key: str
    label: str
    type: Literal["text", "password", "url", "number", "boolean", "select"] = "text"
    required: bool = True
    default: Any = None
    placeholder: Optional[str] = None
    help_text: Optional[str] = None
    options: Optional[List[Dict[str, Any]]] = None


class PluginMetadataSchema(BaseModel):
    key: str
    name: str
    version: str = "1.0.0"
    author: Optional[str] = None
    description: Optional[str] = None
    homepage: Optional[str] = None
    requires_credentials: bool = True
    default_base_url: Optional[str] = None
    config_fields: List[ConfigFieldSchema] = []


# ── 绑定 CRUD ────────────────────────────────────────────────
class PluginBindingCreate(BaseModel):
    plugin_key: str = Field(..., min_length=1, max_length=64, description="插件 key")
    display_name: Optional[str] = Field(None, max_length=255)
    base_url: Optional[str] = Field(None, max_length=1024)
    username: Optional[str] = Field(None, max_length=255)
    password: Optional[str] = Field(None, max_length=512, description="明文，将被加密存储")
    config: Dict[str, Any] = Field(default_factory=dict, description="插件自定义配置")
    is_enabled: bool = True


class PluginBindingUpdate(BaseModel):
    display_name: Optional[str] = Field(None, max_length=255)
    base_url: Optional[str] = Field(None, max_length=1024)
    username: Optional[str] = Field(None, max_length=255)
    # 密码：None=不改；空串=清空；非空=更新
    password: Optional[str] = Field(None, max_length=512)
    config: Optional[Dict[str, Any]] = None
    is_enabled: Optional[bool] = None


class PluginBindingResponse(BaseModel):
    id: str
    plugin_key: str
    plugin_name: Optional[str] = None  # 运行时从注册表补充
    display_name: Optional[str] = None
    base_url: Optional[str] = None
    username: Optional[str] = None
    has_password: bool = False
    config: Dict[str, Any] = {}
    is_enabled: bool = True
    has_session: bool = False  # 是否有缓存会话
    session_expires_at: Optional[datetime] = None
    last_error: Optional[str] = None
    last_sync_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── 操作结果 ─────────────────────────────────────────────────
class PluginTestResult(BaseModel):
    """测试登录结果。"""
    success: bool
    message: str


class RemoteLessonSchema(BaseModel):
    external_id: str
    title: str
    order: int = 0
    duration: Optional[float] = None
    media_ref: Dict[str, Any] = {}


class RemoteCourseSchema(BaseModel):
    external_id: str
    title: str
    description: Optional[str] = None
    cover_url: Optional[str] = None
    lessons: List[RemoteLessonSchema] = []


class CatalogResponse(BaseModel):
    """课程目录同步结果。"""
    binding_id: str
    course_count: int
    lesson_count: int
    courses: List[RemoteCourseSchema] = []


class MediaResolveRequest(BaseModel):
    """解析媒体请求：给出课时引用信息。"""
    external_id: str = Field(..., description="课时 external_id")
    title: Optional[str] = Field(None, description="课时标题（可选）")
    media_ref: Dict[str, Any] = Field(default_factory=dict, description="解析所需引用信息")
    include_playlist: bool = Field(False, description="是否同时拉取 m3u 文本内容")


class MediaResolveResponse(BaseModel):
    kind: str = "m3u8"
    url: str
    headers: Dict[str, str] = {}
    playlist: Optional[str] = None  # include_playlist=True 时返回 m3u 文本
