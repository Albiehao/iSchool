"""Subject 科目 Schema"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class SubjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    sort_order: int = 0


class SubjectCreate(SubjectBase):
    pass


class SubjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None


class SubjectResponse(SubjectBase):
    id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SubjectListResponse(BaseModel):
    items: List[SubjectResponse]
    total: int
