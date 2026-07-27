"""API Key Schema"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ApiKeyCreate(BaseModel):
    """创建 API Key"""
    name: str


class ApiKeyResponse(BaseModel):
    """API Key 响应（列表用，不含明文）"""
    id: str
    name: str
    prefix: str
    last_used_at: Optional[str] = None
    is_active: bool
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


class ApiKeyCreatedResponse(BaseModel):
    """API Key 创建响应（含一次明文）"""
    id: str
    name: str
    plain_key: str
    prefix: str
    created_at: Optional[str] = None


class ApiKeyListResponse(BaseModel):
    """API Key 列表响应"""
    code: int = 200
    data: List[ApiKeyResponse]
