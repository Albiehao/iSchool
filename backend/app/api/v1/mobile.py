"""Mobile API — 移动端专注计时同步"""
import uuid
from datetime import datetime, timezone, timedelta, date
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.subject import Subject
from app.models.daily_activity import DailyActivity, DailySubjectActivity
from app.models.mobile_focus_sync import MobileFocusSync

router = APIRouter(prefix="/mobile", tags=["移动端同步"])


# ── Schemas ──────────────────────────────────────────────────────

class FocusSyncRequest(BaseModel):
    """专注时间同步请求"""
    record_id: Optional[str] = Field(None, max_length=64)  # 客户端 UUID；提供后可安全重试
    focus_seconds: int = Field(..., le=86400)              # 本次专注秒数（增量）
    date: Optional[str] = None              # 日期 YYYY-MM-DD，默认当天
    subject_id: Optional[str] = None        # 可选：关联学科


class SyncResultRequest(BaseModel):
    """批量同步请求"""
    date: Optional[str] = None              # 日期 YYYY-MM-DD，默认当天
    records: List[FocusSyncRequest] = Field(..., max_length=500)  # 多条记录


class FocusInfo(BaseModel):
    """专注时间信息"""
    total_focus_seconds: int = 0
    today_focus_seconds: int = 0
    weekly_data: list = []


# ── Endpoints ────────────────────────────────────────────────────

@router.get("/subjects")
def mobile_subjects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取全部学科列表（移动端绑定用，无需管理员权限）"""
    items = db.query(Subject).order_by(Subject.sort_order, Subject.name).all()
    return {
        "code": 200,
        "data": {
            "items": [
                {
                    "id": s.id,
                    "name": s.name,
                    "description": s.description,
                }
                for s in items
            ],
            "total": len(items),
        }
    }


@router.get("/subjects/mine")
def my_subjects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取与当前用户学习记录相关联的学科列表"""
    # 查询用户有学习记录的学科（通过 DailySubjectActivity）
    subject_ids = (
        db.query(DailySubjectActivity.subject_id)
        .filter(DailySubjectActivity.user_id == current_user.id)
        .distinct()
        .all()
    )
    ids = [row[0] for row in subject_ids if row[0]]
    if not ids:
        return {"code": 200, "data": {"items": [], "total": 0}}

    items = db.query(Subject).filter(Subject.id.in_(ids)).order_by(Subject.sort_order, Subject.name).all()
    return {
        "code": 200,
        "data": {
            "items": [
                {
                    "id": s.id,
                    "name": s.name,
                    "description": s.description,
                }
                for s in items
            ],
            "total": len(items),
        }
    }


@router.post("/sync")
def sync_focus(
    data: FocusSyncRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """移动端上报专注时间（增量，自动入库）"""
    if data.focus_seconds <= 0:
        return {"code": 200, "message": "ok"}
    if data.focus_seconds > 86400:
        raise HTTPException(status_code=400, detail="单次计时不能超过 24 小时")

    today = date.today()
    if data.date:
        try:
            today = datetime.strptime(data.date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD")

    accepted = _save_focus(
        db=db,
        user_id=current_user.id,
        target_date=today,
        focus_seconds=data.focus_seconds,
        subject_id=data.subject_id,
        record_id=data.record_id,
    )

    db.commit()
    return {
        "code": 200,
        "message": "专注时间已同步" if accepted else "记录已同步，无需重复提交",
        "data": {"accepted": accepted, "record_id": data.record_id},
    }


@router.post("/sync/batch")
def sync_focus_batch(
    data: SyncResultRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """批量上报专注时间（适用于一段学习结束后一次性同步）"""
    if not data.records:
        return {"code": 200, "message": "ok"}

    today = date.today()
    if data.date:
        try:
            today = datetime.strptime(data.date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD")

    total_synced = 0
    accepted_ids = []
    duplicate_ids = []

    for record in data.records:
        if record.focus_seconds <= 0:
            continue
        if record.focus_seconds > 86400:
            continue
        rec_date = today
        if record.date:
            try:
                rec_date = datetime.strptime(record.date, "%Y-%m-%d").date()
            except ValueError:
                continue

        accepted = _save_focus(
            db=db,
            user_id=current_user.id,
            target_date=rec_date,
            focus_seconds=record.focus_seconds,
            subject_id=record.subject_id,
            record_id=record.record_id,
        )
        if accepted:
            total_synced += record.focus_seconds
            if record.record_id:
                accepted_ids.append(record.record_id)
        elif record.record_id:
            duplicate_ids.append(record.record_id)

    db.commit()
    return {
        "code": 200,
        "message": f"已同步 {total_synced} 秒专注时间",
        "data": {
            "accepted_record_ids": accepted_ids,
            "duplicate_record_ids": duplicate_ids,
        },
    }


@router.get("/stats")
def mobile_stats(
    date_str: Optional[str] = Query(None, alias="date"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取专注统计：今日 + 最近 7 天分布"""
    today = date.today()
    if date_str:
        try:
            today = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD")

    first_day = today - timedelta(days=6)

    # 今日
    today_activity = db.query(DailyActivity).filter(
        DailyActivity.user_id == current_user.id,
        DailyActivity.date == today,
    ).first()

    today_seconds = today_activity.focus_seconds if today_activity else 0

    # 近日总专注（7 天）
    total_seconds = (
        db.query(func.coalesce(func.sum(DailyActivity.focus_seconds), 0))
        .filter(
            DailyActivity.user_id == current_user.id,
            DailyActivity.date >= first_day,
            DailyActivity.date <= today,
        )
        .scalar()
    ) or 0

    # 每周分布（7天逐日）
    rows = (
        db.query(DailyActivity.date, DailyActivity.focus_seconds)
        .filter(
            DailyActivity.user_id == current_user.id,
            DailyActivity.date >= first_day,
            DailyActivity.date <= today,
        )
        .order_by(DailyActivity.date)
        .all()
    )

    # 填充完整 7 天
    week_map = {r.date: r.focus_seconds for r in rows}
    weekly_data = []
    for i in range(7):
        d = first_day + timedelta(days=i)
        weekly_data.append({
            "date": d.isoformat(),
            "focus_seconds": week_map.get(d, 0),
        })

    return {
        "code": 200,
        "data": {
            "today_focus_seconds": today_seconds,
            "total_focus_seconds_7d": total_seconds,
            "weekly": weekly_data,
        }
    }


@router.get("/stats/subject")
def mobile_subject_stats(
    subject_id: str = Query(...),
    days: int = Query(7, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取指定学科的近日专注统计"""
    from datetime import timedelta

    today = date.today()
    first_day = today - timedelta(days=days - 1)

    total_minutes = (
        db.query(func.coalesce(func.sum(DailySubjectActivity.minutes_watched), 0))
        .filter(
            DailySubjectActivity.user_id == current_user.id,
            DailySubjectActivity.subject_id == subject_id,
            DailySubjectActivity.date >= first_day,
            DailySubjectActivity.date <= today,
        )
        .scalar()
    ) or 0

    return {
        "code": 200,
        "data": {
            "subject_id": subject_id,
            "total_minutes": total_minutes,
            "days": days,
        }
    }


# ── 内部辅助 ─────────────────────────────────────────────────────

def _save_focus(
    db: Session,
    user_id: str,
    target_date: date,
    focus_seconds: int,
    subject_id: Optional[str] = None,
    record_id: Optional[str] = None,
) -> bool:
    """保存单条专注记录"""
    if record_id:
        existing = db.query(MobileFocusSync).filter(
            MobileFocusSync.user_id == user_id,
            MobileFocusSync.client_record_id == record_id,
        ).first()
        if existing:
            return False

    if subject_id:
        subject_exists = db.query(Subject.id).filter(Subject.id == subject_id).first()
        if not subject_exists:
            raise HTTPException(status_code=404, detail="科目不存在")

    activity = db.query(DailyActivity).filter(
        DailyActivity.user_id == user_id,
        DailyActivity.date == target_date,
    ).first()

    if activity:
        activity.focus_seconds += focus_seconds
    else:
        activity = DailyActivity(
            id=str(uuid.uuid4()),
            user_id=user_id,
            date=target_date,
            minutes_watched=0,
            focus_seconds=focus_seconds,
            courses_played=0,
        )
        db.add(activity)

    if subject_id:
        sub_activity = db.query(DailySubjectActivity).filter(
            DailySubjectActivity.user_id == user_id,
            DailySubjectActivity.subject_id == subject_id,
            DailySubjectActivity.date == target_date,
        ).first()

        extra_minutes = max(1, focus_seconds // 60)
        if sub_activity:
            sub_activity.minutes_watched += extra_minutes
        else:
            sub_activity = DailySubjectActivity(
                id=str(uuid.uuid4()),
                user_id=user_id,
                subject_id=subject_id,
                date=target_date,
                minutes_watched=extra_minutes,
            )
            db.add(sub_activity)

    if record_id:
        db.add(MobileFocusSync(
            id=str(uuid.uuid4()),
            user_id=user_id,
            client_record_id=record_id,
            subject_id=subject_id,
            focus_seconds=focus_seconds,
            study_date=target_date.isoformat(),
        ))

    return True
