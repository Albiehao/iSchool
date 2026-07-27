"""系统日志 Schema"""
from pydantic import BaseModel
from typing import Optional, Any


class LogItem(BaseModel):
    id: str
    level: str
    category: str
    message: str
    detail: Optional[Any] = None
    user_id: Optional[str] = None
    created_at: str


class LogListResponse(BaseModel):
    items: list[LogItem]
    total: int
    page: int
    page_size: int
