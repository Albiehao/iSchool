"""学习扩展 Schema：作息表/书本/复习统计/长期规划/冲刺"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date


# ── 作息表 ─────────────────────────────────────────────────────

class ScheduleCreate(BaseModel):
    time_slot: str
    activity: str
    duration_hours: float = 0
    note: Optional[str] = None
    tag: Optional[str] = None
    sort_order: int = 0


class ScheduleUpdate(BaseModel):
    time_slot: Optional[str] = None
    activity: Optional[str] = None
    duration_hours: Optional[float] = None
    note: Optional[str] = None
    tag: Optional[str] = None
    sort_order: Optional[int] = None


class ScheduleResponse(BaseModel):
    id: str
    time_slot: str
    activity: str
    duration_hours: float
    note: Optional[str] = None
    tag: Optional[str] = None
    sort_order: int
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


# ── 书本 ───────────────────────────────────────────────────────

class TextbookCreate(BaseModel):
    teacher: Optional[str] = None
    book_name: str
    subject_id: Optional[str] = None
    note: Optional[str] = None
    sort_order: int = 0


class TextbookUpdate(BaseModel):
    teacher: Optional[str] = None
    book_name: Optional[str] = None
    subject_id: Optional[str] = None
    note: Optional[str] = None
    sort_order: Optional[int] = None


class TextbookResponse(BaseModel):
    id: str
    teacher: Optional[str] = None
    book_name: str
    subject_id: Optional[str] = None
    subject_name: Optional[str] = None
    note: Optional[str] = None
    sort_order: int
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


# ── 复习统计 ───────────────────────────────────────────────────

class ReviewStatCreate(BaseModel):
    date: str  # YYYY-MM-DD
    new_words: int = 0
    review_words: int = 0
    study_minutes: int = 0
    note: Optional[str] = None
    efficiency: Optional[float] = None


class ReviewStatUpdate(BaseModel):
    new_words: Optional[int] = None
    review_words: Optional[int] = None
    study_minutes: Optional[int] = None
    note: Optional[str] = None
    efficiency: Optional[float] = None


class ReviewStatResponse(BaseModel):
    id: str
    date: str
    new_words: int
    review_words: int
    study_minutes: int
    note: Optional[str] = None
    efficiency: Optional[float] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


# ── 长期规划（甘特图）───────────────────────────────────────────

class LongTermPlanCreate(BaseModel):
    milestone: str
    subject_id: Optional[str] = None
    start_date: Optional[str] = None  # YYYY-MM-DD
    end_date: Optional[str] = None
    status: str = "未开始"
    priority: str = "中"
    note: Optional[str] = None


class LongTermPlanUpdate(BaseModel):
    milestone: Optional[str] = None
    subject_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    note: Optional[str] = None


class LongTermPlanResponse(BaseModel):
    id: str
    milestone: str
    subject_id: Optional[str] = None
    subject_name: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    status: str
    priority: str
    note: Optional[str] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


# ── 考前冲刺专项突破 ────────────────────────────────────────────

class SprintGoalCreate(BaseModel):
    content: str
    note: Optional[str] = None
    sort_order: int = 0


class SprintGoalUpdate(BaseModel):
    content: Optional[str] = None
    note: Optional[str] = None
    sort_order: Optional[int] = None


class SprintGoalResponse(BaseModel):
    id: str
    content: str
    note: Optional[str] = None
    sort_order: int
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
