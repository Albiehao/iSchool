"""专注学习 API 路由（计时器）

提供两个端点：
  GET  /study/subjects   列出可选科目（普通用户可用）
  POST /study/timer      提交计时完成的学习时长
"""
from datetime import date, datetime, timezone
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.daily_activity import DailyActivity, DailySubjectActivity
from app.models.subject import Subject
from app.models.user import User

router = APIRouter()


# ── Schemas ────────────────────────────────────────────────
class TimerRequest(BaseModel):
    subject_id: str
    minutes: int


class SubjectBrief(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    sort_order: int = 0


# ── GET /study/subjects — 获取可选科目列表 ─────────────────
@router.get("/study/subjects", response_model=dict)
def list_study_subjects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取可选科目列表（所有登录用户可用，不限于 admin）。"""
    items = db.query(Subject).order_by(Subject.sort_order, Subject.name).all()
    return {
        "code": 200,
        "data": {
            "items": [
                SubjectBrief(
                    id=s.id,
                    name=s.name,
                    description=s.description,
                    sort_order=s.sort_order,
                ).model_dump()
                for s in items
            ],
            "total": len(items),
        },
    }


# ── POST /study/timer — 提交计时学习时长 ─────────────────
@router.post("/study/timer", response_model=dict)
def submit_timer_minutes(
    data: TimerRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """提交计时完成的学习时长，计入 DailyActivity + DailySubjectActivity。"""
    if data.minutes <= 0:
        raise HTTPException(status_code=400, detail="分钟数必须大于 0")
    if data.minutes > 1440:
        raise HTTPException(status_code=400, detail="单次计时不能超过 24 小时")

    # 验证 subject 存在
    subject = db.query(Subject).filter(Subject.id == data.subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="科目不存在")

    today = datetime.now(timezone.utc).date()

    # ── 1. 更新总学习时长 ──
    activity = db.query(DailyActivity).filter(
        DailyActivity.user_id == current_user.id,
        DailyActivity.date == today,
    ).first()
    if activity:
        activity.minutes_watched += data.minutes
    else:
        activity = DailyActivity(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            date=today,
            minutes_watched=data.minutes,
            courses_played=0,
        )
        db.add(activity)

    # ── 2. 更新学科学习时长 ──
    sub_activity = db.query(DailySubjectActivity).filter(
        DailySubjectActivity.user_id == current_user.id,
        DailySubjectActivity.subject_id == data.subject_id,
        DailySubjectActivity.date == today,
    ).first()
    if sub_activity:
        sub_activity.minutes_watched += data.minutes
    else:
        sub_activity = DailySubjectActivity(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            subject_id=data.subject_id,
            date=today,
            minutes_watched=data.minutes,
        )
        db.add(sub_activity)

    db.commit()

    return {"code": 200, "message": "学习时长已记录"}
