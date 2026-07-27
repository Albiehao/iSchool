# course_group.py - CourseGroup schemas
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class CourseGroupCreate(BaseModel):
    """创建课程组请求"""
    name: str = Field(..., min_length=1, max_length=255, description="课程组名称")
    description: Optional[str] = Field(None, max_length=500, description="课程组描述")
    folder_path: Optional[str] = Field(None, max_length=1024, description="绑定的文件夹路径（可选）")
    category_id: Optional[str] = Field(None, description="课程组分类ID")
    sort_order: int = Field(0, ge=0, description="排序顺序")
    cover_image: Optional[str] = Field(None, max_length=1024, description="封面图片URL")


class CourseGroupUpdate(BaseModel):
    """更新课程组请求"""
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="课程组名称")
    description: Optional[str] = Field(None, max_length=500, description="课程组描述")
    sort_order: Optional[int] = Field(None, ge=0, description="排序顺序")
    is_active: Optional[bool] = Field(None, description="是否启用")
    category_id: Optional[str] = Field(None, description="课程组分类ID")
    cover_image: Optional[str] = Field(None, max_length=1024, description="封面图片URL")
    course_ids: Optional[List[str]] = Field(None, description="关联的课程ID列表")


class CourseGroupResponse(BaseModel):
    """课程组响应"""
    id: str
    name: str
    description: Optional[str] = None
    folder_path: Optional[str] = None
    course_count: int = 0
    total_duration: float = 0
    sort_order: int = 0
    is_active: bool = True
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    uploader_id: Optional[str] = None
    uploader_name: Optional[str] = None
    cover_image: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CourseGroupListResponse(BaseModel):
    """课程组列表响应"""
    items: list[CourseGroupResponse]
    total: int
