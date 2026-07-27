"""每日任务 Schema"""
from pydantic import BaseModel, Field
from typing import Literal, Optional, List


class DailyTaskCreate(BaseModel):
    """创建任务"""
    date: str  # YYYY-MM-DD
    content: str = Field(min_length=1, max_length=2000)
    task_type: Literal["video_task", "generic"] = "video_task"
    priority: Literal["高", "中", "低"] = "中"
    subject_id: Optional[str] = None
    course_id: Optional[str] = None
    chapter_id: Optional[str] = None
    estimated_minutes: int = Field(default=0, ge=0, le=1440)
    planned_start_at: Optional[str] = None  # ISO datetime
    planned_end_at: Optional[str] = None
    notes: Optional[str] = None
    study_record: Optional[str] = None
    parent_id: Optional[str] = None
    sort_order: int = 0


class DailyTaskUpdate(BaseModel):
    """更新任务"""
    content: Optional[str] = None
    task_type: Optional[Literal["video_task", "generic"]] = None
    priority: Optional[Literal["高", "中", "低"]] = None
    subject_id: Optional[str] = None
    course_id: Optional[str] = None
    chapter_id: Optional[str] = None
    estimated_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    actual_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    planned_start_at: Optional[str] = None
    planned_end_at: Optional[str] = None
    notes: Optional[str] = None
    study_record: Optional[str] = None
    status: Optional[Literal["未开始", "进行中", "已完成"]] = None
    completion_quality: Optional[Literal["仓促", "正好", "轻松"]] = None
    sort_order: Optional[int] = None


class DailyTaskStatusUpdate(BaseModel):
    """更新任务状态"""
    status: Literal["未开始", "进行中", "已完成"]
    completion_quality: Optional[Literal["仓促", "正好", "轻松"]] = None
    actual_minutes: Optional[int] = Field(default=None, ge=0, le=1440)


class DailyTaskReorder(BaseModel):
    """拖拽排序"""
    items: List[dict]  # [{id, sort_order}]


class DailyTaskResponse(BaseModel):
    """任务响应"""
    id: str
    date: str
    content: str
    task_type: str = "video_task"
    priority: str
    subject_id: Optional[str] = None
    subject_name: Optional[str] = None
    course_id: Optional[str] = None
    course_name: Optional[str] = None
    chapter_id: Optional[str] = None
    chapter_name: Optional[str] = None
    estimated_minutes: int
    actual_minutes: int
    status: str
    completion_quality: Optional[str] = None
    is_overtime: Optional[bool] = None
    sort_order: int
    parent_id: Optional[str] = None
    planned_start_at: Optional[str] = None
    planned_end_at: Optional[str] = None
    actual_start_at: Optional[str] = None
    actual_end_at: Optional[str] = None
    completed_at: Optional[str] = None
    notes: Optional[str] = None
    study_record: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class DailyTaskListResponse(BaseModel):
    """任务列表响应"""
    code: int = 200
    data: List[DailyTaskResponse]


class DailyCheckinResponse(BaseModel):
    """打卡统计响应"""
    date: str
    total_tasks: int
    completed_tasks: int
    completion_rate: float
    total_estimated_minutes: int
    total_actual_minutes: int
