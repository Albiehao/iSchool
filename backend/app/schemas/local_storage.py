"""LocalStorage Pydantic schemas"""
from datetime import datetime
from pydantic import BaseModel
from typing import Optional


class LocalStorageBase(BaseModel):
    alias: str
    path: str
    description: Optional[str] = None
    is_enabled: bool = True


class LocalStorageCreate(LocalStorageBase):
    pass


class LocalStorageUpdate(BaseModel):
    alias: Optional[str] = None
    path: Optional[str] = None
    description: Optional[str] = None
    is_enabled: Optional[bool] = None


class LocalStorageResponse(LocalStorageBase):
    id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
