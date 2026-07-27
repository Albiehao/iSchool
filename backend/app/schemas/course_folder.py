"""CourseFolder 课程文件夹关联 Schema"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CourseFolderBase(BaseModel):
    course_id: Optional[str] = None
    folder_path: str
    label: Optional[str] = None
    sort_order: int = 0


class CourseFolderCreate(CourseFolderBase):
    pass


class CourseFolderUpdate(BaseModel):
    label: Optional[str] = None
    sort_order: Optional[int] = None


class CourseFolderResponse(CourseFolderBase):
    id: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CourseFolderListResponse(BaseModel):
    items: List[CourseFolderResponse]
    total: int


class BatchCourseFolderCreate(BaseModel):
    """批量添加文件夹"""
    folders: List[CourseFolderBase]
