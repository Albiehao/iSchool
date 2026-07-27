"""CourseCategory 课程分类 Schema"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CourseCategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    sort_order: int = 0


class CourseCategoryCreate(CourseCategoryBase):
    pass


class CourseCategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None


class CourseCategoryResponse(CourseCategoryBase):
    id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CourseCategoryListResponse(BaseModel):
    items: List[CourseCategoryResponse]
    total: int
