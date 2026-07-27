"""CourseChapter 课程章节 Schema"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CourseChapterBase(BaseModel):
    course_id: Optional[str] = None
    folder_id: Optional[str] = None
    name: str
    file_path: str
    file_name: str
    duration: float = 0
    file_size: int = 0
    sort_order: int = 0


class CourseChapterCreate(CourseChapterBase):
    pass


class CourseChapterUpdate(BaseModel):
    name: Optional[str] = None
    file_path: Optional[str] = None
    file_name: Optional[str] = None
    duration: Optional[float] = None
    file_size: Optional[int] = None
    sort_order: Optional[int] = None


class CourseChapterResponse(CourseChapterBase):
    id: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CourseChapterListResponse(BaseModel):
    items: List[CourseChapterResponse]
    total: int
