"""进度 Schema"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ProgressBase(BaseModel):
    """进度基础 Schema"""
    course_id: str
    last_position: float = 0


class ProgressCreate(BaseModel):
    """创建/更新进度请求 Schema"""
    position: float
    is_completed: bool = False
    chapter_id: Optional[str] = None
    played_seconds: Optional[float] = None


class ProgressUpdate(BaseModel):
    """更新进度请求 Schema"""
    position: float
    is_completed: bool = False
    chapter_id: Optional[str] = None
    played_seconds: Optional[float] = None


class ProgressResponse(BaseModel):
    """进度响应 Schema"""
    id: str
    course_id: str
    chapter_id: Optional[str] = None
    is_completed: bool = False
    progress_percent: float = 0
    last_position: float
    last_played_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
