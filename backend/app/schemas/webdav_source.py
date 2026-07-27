# webdav_source.py - WebDAV 源 Pydantic Schemas
import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")


class WebDAVSourceCreate(BaseModel):
    """新建 WebDAV 源"""
    name: str = Field(..., min_length=1, max_length=64, description="挂载别名，将作为 /videos/<name> 子目录名")
    display_name: Optional[str] = Field(None, max_length=255, description="展示名，可含中文")
    url: str = Field(..., min_length=1, max_length=1024, description="WebDAV URL")
    vendor: str = Field("other", max_length=32, description="rclone webdav vendor")
    username: Optional[str] = Field(None, max_length=255, description="账号，匿名可不填")
    password: Optional[str] = Field(None, max_length=512, description="密码明文，将被 rclone obscure 后保存")
    read_only: bool = True
    is_enabled: bool = True

    @field_validator("name")
    @classmethod
    def _validate_name(cls, v: str) -> str:
        if not NAME_PATTERN.match(v):
            raise ValueError("name 只能包含字母、数字、下划线、连字符")
        return v

    @field_validator("url")
    @classmethod
    def _validate_url(cls, v: str) -> str:
        v = v.strip()
        if not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("url 必须以 http:// 或 https:// 开头")
        return v


class WebDAVSourceUpdate(BaseModel):
    """更新 WebDAV 源（name 不可改）"""
    display_name: Optional[str] = Field(None, max_length=255)
    url: Optional[str] = Field(None, min_length=1, max_length=1024)
    vendor: Optional[str] = Field(None, max_length=32)
    username: Optional[str] = Field(None, max_length=255)
    # 密码：None=不修改；空字符串=清空；非空=更新
    password: Optional[str] = Field(None, max_length=512)
    read_only: Optional[bool] = None
    is_enabled: Optional[bool] = None

    @field_validator("url")
    @classmethod
    def _validate_url(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("url 必须以 http:// 或 https:// 开头")
        return v


class WebDAVSourceResponse(BaseModel):
    """WebDAV 源响应（含运行时挂载状态）"""
    id: str
    name: str
    display_name: Optional[str] = None
    url: str
    vendor: str = "other"
    username: Optional[str] = None
    has_password: bool = False  # 是否设置了密码（不回传密文）
    read_only: bool = True
    is_enabled: bool = True
    last_mount_error: Optional[str] = None
    # 运行时字段（不在 DB 里）
    mount_point: str = ""            # 实际挂载路径 /videos/<name>
    is_mounted: bool = False         # 当前是否已挂载
    process_alive: bool = False      # rclone 子进程是否存活
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WebDAVSourceListResponse(BaseModel):
    items: list[WebDAVSourceResponse]
    total: int


class WebDAVSourceTestPayload(BaseModel):
    """测试连接请求（无需 name）"""
    source_id: Optional[str] = Field(
        None,
        max_length=36,
        description="编辑已有源时传入；password 留空则复用已保存的密码",
    )
    url: str = Field(..., min_length=1, max_length=1024)
    vendor: str = Field("other", max_length=32)
    username: Optional[str] = Field(None, max_length=255)
    password: Optional[str] = Field(None, max_length=512)

    @field_validator("url")
    @classmethod
    def _validate_url(cls, v: str) -> str:
        v = v.strip()
        if not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("url 必须以 http:// 或 https:// 开头")
        return v


class WebDAVTestResult(BaseModel):
    """连接测试结果"""
    success: bool
    message: str
    entries: list[str] = []  # 探测到的顶层目录（成功时最多 20 个）
