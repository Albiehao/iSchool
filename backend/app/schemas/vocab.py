"""单词背诵 Schema"""
from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field


class VocabRecordCreate(BaseModel):
    """创建单词背诵记录"""

    date: Optional[str] = Field(None, description="日期 YYYY-MM-DD，缺省为今天")
    minutes: int = Field(..., ge=1, description="学习分钟数")
    new_words: int = Field(..., ge=0, description="新学单词数")
    review_words: int = Field(..., ge=0, description="复习单词数")


class VocabRecordUpdate(BaseModel):
    """更新单词背诵记录"""

    minutes: Optional[int] = Field(None, ge=1, description="学习分钟数")
    new_words: Optional[int] = Field(None, ge=0, description="新学单词数")
    review_words: Optional[int] = Field(None, ge=0, description="复习单词数")


class VocabRecordResponse(BaseModel):
    """单词背诵记录响应"""

    id: str
    date: str
    minutes: int
    new_words: int
    review_words: int
    created_at: str
    updated_at: str


class VocabStatsResponse(BaseModel):
    """单词背诵统计响应"""

    total_minutes: int = 0
    total_new_words: int = 0
    total_review_words: int = 0
    records_count: int = 0
    records: List[VocabRecordResponse] = []
