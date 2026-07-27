"""笔记 Schema"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class NoteCreate(BaseModel):
    """创建笔记"""
    course_id: str
    chapter_id: Optional[str] = None
    timestamp: float
    content: str
    note_type: str = "note"
    screenshot_path: Optional[str] = None


class NoteUpdate(BaseModel):
    """更新笔记"""
    content: Optional[str] = None
    timestamp: Optional[float] = None


class NoteResponse(BaseModel):
    """笔记响应"""
    id: str
    course_id: str
    chapter_id: Optional[str] = None
    timestamp: float
    content: str
    note_type: str
    screenshot_path: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
