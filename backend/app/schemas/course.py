"""课程 Schema"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ProgressBrief(BaseModel):
    """课程进度简要"""
    id: Optional[str] = None
    course_id: Optional[str] = None
    chapter_id: Optional[str] = None
    is_completed: bool = False
    progress_percent: float = 0
    last_position: float = 0
    last_played_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SubjectBrief(BaseModel):
    id: str
    name: str

    class Config:
        from_attributes = True


class CategoryBrief(BaseModel):
    id: str
    name: str

    class Config:
        from_attributes = True


class ChapterBrief(BaseModel):
    id: str
    name: str
    duration: float = 0
    file_name: str
    file_size: int = 0
    folder_id: Optional[str] = None
    sort_order: int = 0

    class Config:
        from_attributes = True


class CourseBase(BaseModel):
    """课程基础 Schema（新模型，解绑视频文件）"""
    name: str
    description: Optional[str] = None
    subject_id: Optional[str] = None
    category_id: Optional[str] = None
    cover_image: Optional[str] = None
    sort_order: Optional[int] = None
    thumbnail_path: Optional[str] = None
    course_group_id: Optional[str] = None


class CourseCreate(CourseBase):
    """创建课程 Schema"""
    id: Optional[str] = None


class CourseUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    subject_id: Optional[str] = None
    category_id: Optional[str] = None
    cover_image: Optional[str] = None
    sort_order: Optional[int] = None
    thumbnail_path: Optional[str] = None
    course_group_id: Optional[str] = None


class CourseResponse(CourseBase):
    """课程响应 Schema"""
    id: str
    # 新字段
    subject: Optional[SubjectBrief] = None
    category: Optional[CategoryBrief] = None
    chapters: Optional[List[ChapterBrief]] = None
    chapter_count: Optional[int] = None
    total_duration: Optional[float] = None
    # 旧字段兼容
    progress: Optional[ProgressBrief] = None
    uploader_id: Optional[str] = None
    uploader_name: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CourseListResponse(BaseModel):
    """课程列表响应 Schema"""
    items: List[CourseResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ScanResult(BaseModel):
    """扫描结果 Schema"""
    total_scanned: int = 0
    new_added: int = 0
    updated: int = 0
    deleted: int = 0
    errors: List[str] = []


class ScanRequest(BaseModel):
    """扫描请求 Schema"""
    folder_path: Optional[str] = None


# ─── 播放页数据 Schema ────────────────────────────────


class ChapterProgressBrief(BaseModel):
    """章节进度简要（播放页用）"""
    last_position: float = 0
    progress_percent: float = 0
    is_completed: bool = False
    last_played_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ChapterWithProgress(BaseModel):
    """章节信息 + 当前用户进度"""
    id: str
    name: str
    file_name: str
    file_path: str = ""
    duration: float = 0
    sort_order: int = 0
    progress: Optional[ChapterProgressBrief] = None
    thumbnail_url: Optional[str] = None


class FolderWithChapters(BaseModel):
    """文件夹 + 其下的章节列表"""
    id: str
    label: Optional[str] = None
    folder_path: Optional[str] = None
    sort_order: int = 0
    chapters: List[ChapterWithProgress] = []


class CoursePlayerData(BaseModel):
    """播放页完整数据"""
    course: CourseResponse
    folders: List[FolderWithChapters] = []
