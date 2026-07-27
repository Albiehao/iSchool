"""单词背诵统计 API 路由

- GET    /vocab-study           获取当前用户的单词背诵记录
- POST   /vocab-study           创建/更新当日单词背诵记录
- DELETE /vocab-study/{id}      删除记录
"""
from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.vocab_record import DailyVocabRecord
from app.schemas.vocab import (
    VocabRecordCreate,
    VocabRecordResponse,
    VocabStatsResponse,
)
from app.services.study_sync_service import sync_vocab_to_activity

router = APIRouter()


def _record_to_response(r: DailyVocabRecord) -> VocabRecordResponse:
    return VocabRecordResponse(
        id=r.id,
        date=r.date.isoformat(),
        minutes=r.minutes,
        new_words=r.new_words,
        review_words=r.review_words,
        created_at=r.created_at.isoformat() if r.created_at else "",
        updated_at=r.updated_at.isoformat() if r.updated_at else "",
    )


@router.get("/vocab-study", response_model=dict)
def get_vocab_records(
    date: Optional[str] = Query(None, description="查询日期 YYYY-MM-DD"),
    start_date: Optional[str] = Query(None, description="起始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户的单词背诵记录。

    不传参数返回今天记录。
    """
    query = db.query(DailyVocabRecord).filter(
        DailyVocabRecord.user_id == current_user.id
    )

    if date:
        d = datetime.strptime(date, "%Y-%m-%d").date()
        query = query.filter(DailyVocabRecord.date == d)
    elif start_date and end_date:
        sd = datetime.strptime(start_date, "%Y-%m-%d").date()
        ed = datetime.strptime(end_date, "%Y-%m-%d").date()
        query = query.filter(
            DailyVocabRecord.date >= sd,
            DailyVocabRecord.date <= ed,
        )
    else:
        today = datetime.now(timezone.utc).date()
        query = query.filter(DailyVocabRecord.date == today)

    records = query.order_by(DailyVocabRecord.date.desc()).all()

    total_minutes = sum(r.minutes for r in records)
    total_new_words = sum(r.new_words for r in records)
    total_review_words = sum(r.review_words for r in records)

    return {
        "code": 200,
        "message": "success",
        "data": {
            "total_minutes": total_minutes,
            "total_new_words": total_new_words,
            "total_review_words": total_review_words,
            "records_count": len(records),
            "records": [_record_to_response(r) for r in records],
        },
    }


@router.post("/vocab-study", response_model=dict)
def create_or_update_vocab_record(
    payload: VocabRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建或更新当日（或指定日期）的单词背诵记录。

    如果当天已有记录则合并更新，否则新建。
    学习时长自动同步到 DailyActivity（总时长）和 DailySubjectActivity（英语学科）。
    """
    # 解析日期
    if payload.date:
        target_date = datetime.strptime(payload.date, "%Y-%m-%d").date()
    else:
        target_date = datetime.now(timezone.utc).date()

    # 查找当天已有记录
    existing = (
        db.query(DailyVocabRecord)
        .filter(
            DailyVocabRecord.user_id == current_user.id,
            DailyVocabRecord.date == target_date,
        )
        .first()
    )

    prev_minutes = existing.minutes if existing else 0

    if existing:
        # 更新
        existing.minutes = payload.minutes
        existing.new_words = payload.new_words
        existing.review_words = payload.review_words
        db.add(existing)
        db.flush()
        record = existing
    else:
        # 创建
        import uuid

        record = DailyVocabRecord(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            date=target_date,
            minutes=payload.minutes,
            new_words=payload.new_words,
            review_words=payload.review_words,
        )
        db.add(record)
        db.flush()

    # 同步学习时长到 DailyActivity / DailySubjectActivity
    sync_vocab_to_activity(
        db,
        user_id=current_user.id,
        target_date=target_date,
        minutes=payload.minutes,
        prev_minutes=prev_minutes,
    )

    db.commit()
    db.refresh(record)

    return {
        "code": 200,
        "message": "记录成功",
        "data": _record_to_response(record).model_dump(),
    }


@router.delete("/vocab-study/{record_id}", response_model=dict)
def delete_vocab_record(
    record_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除单词背诵记录，并减去对应的学习时长。"""
    record = (
        db.query(DailyVocabRecord)
        .filter(
            DailyVocabRecord.id == record_id,
            DailyVocabRecord.user_id == current_user.id,
        )
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")

    # 从学习时长中减去
    sync_vocab_to_activity(
        db,
        user_id=current_user.id,
        target_date=record.date,
        minutes=0,
        prev_minutes=record.minutes,
    )

    db.delete(record)
    db.commit()

    return {"code": 200, "message": "已删除", "data": {"deleted": True}}
