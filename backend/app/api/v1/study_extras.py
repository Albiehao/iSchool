"""学习扩展内部 API（作息表/书本/复习统计/长期规划/冲刺）"""
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.daily_schedule import DailySchedule
from app.models.textbook import Textbook
from app.models.review_stat import ReviewStat
from app.models.long_term_plan import LongTermPlan
from app.models.sprint_goal import SprintGoal
from app.schemas.study_extras import (
    ScheduleCreate, ScheduleUpdate,
    TextbookCreate, TextbookUpdate,
    ReviewStatCreate, ReviewStatUpdate,
    LongTermPlanCreate, LongTermPlanUpdate,
    SprintGoalCreate, SprintGoalUpdate,
)

router = APIRouter(prefix="/study-extras", tags=["学习扩展"])


def _dump_schedule(s):
    return {
        "id": s.id,
        "time_slot": s.time_slot,
        "activity": s.activity,
        "duration_hours": s.duration_hours or 0,
        "note": s.note,
        "tag": s.tag,
        "sort_order": s.sort_order,
    }


def _dump_textbook(t):
    return {
        "id": t.id,
        "teacher": t.teacher,
        "book_name": t.book_name,
        "subject_id": t.subject_id,
        "subject_name": t.subject.name if t.subject else None,
        "note": t.note,
        "sort_order": t.sort_order,
    }


def _dump_review_stat(r):
    return {
        "id": r.id,
        "date": r.date.isoformat() if r.date else "",
        "new_words": r.new_words or 0,
        "review_words": r.review_words or 0,
        "study_minutes": r.study_minutes or 0,
        "note": r.note,
        "efficiency": r.efficiency,
    }


def _dump_plan(p):
    return {
        "id": p.id,
        "milestone": p.milestone,
        "subject_id": p.subject_id,
        "subject_name": p.subject.name if p.subject else None,
        "start_date": p.start_date.isoformat() if p.start_date else None,
        "end_date": p.end_date.isoformat() if p.end_date else None,
        "status": p.status,
        "priority": p.priority,
        "note": p.note,
    }


def _dump_sprint(s):
    return {
        "id": s.id,
        "content": s.content,
        "note": s.note,
        "sort_order": s.sort_order,
    }


# ── 作息表 ──────────────────────────────────────────────────────


@router.get("/schedules")
def list_schedules(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取作息表列表"""
    items = db.query(DailySchedule).filter(
        DailySchedule.user_id == current_user.id,
    ).order_by(DailySchedule.sort_order, DailySchedule.time_slot).all()
    return {"code": 200, "data": [_dump_schedule(s) for s in items]}


@router.post("/schedules")
def create_schedule(
    data: ScheduleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建作息表条目"""
    item = DailySchedule(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        time_slot=data.time_slot,
        activity=data.activity,
        duration_hours=data.duration_hours or 0,
        note=data.note,
        tag=data.tag,
        sort_order=data.sort_order or 0,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "作息表条目已创建", "data": _dump_schedule(item)}


@router.put("/schedules/{item_id}")
def update_schedule(
    item_id: str,
    data: ScheduleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新作息表条目"""
    item = db.query(DailySchedule).filter(
        DailySchedule.id == item_id,
        DailySchedule.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="条目不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "已更新", "data": _dump_schedule(item)}


@router.delete("/schedules/{item_id}")
def delete_schedule(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除作息表条目"""
    item = db.query(DailySchedule).filter(
        DailySchedule.id == item_id,
        DailySchedule.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="条目不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "已删除"}


# ── 书本 ────────────────────────────────────────────────────────


@router.get("/textbooks")
def list_textbooks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取教材列表"""
    items = db.query(Textbook).filter(
        Textbook.user_id == current_user.id,
    ).order_by(Textbook.sort_order, Textbook.book_name).all()
    return {"code": 200, "data": [_dump_textbook(t) for t in items]}


@router.post("/textbooks")
def create_textbook(
    data: TextbookCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """添加教材"""
    item = Textbook(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        teacher=data.teacher,
        book_name=data.book_name,
        subject_id=data.subject_id,
        note=data.note,
        sort_order=data.sort_order or 0,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "教材已添加", "data": _dump_textbook(item)}


@router.put("/textbooks/{item_id}")
def update_textbook(
    item_id: str,
    data: TextbookUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新教材"""
    item = db.query(Textbook).filter(
        Textbook.id == item_id,
        Textbook.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="教材不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "已更新", "data": _dump_textbook(item)}


@router.delete("/textbooks/{item_id}")
def delete_textbook(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除教材"""
    item = db.query(Textbook).filter(
        Textbook.id == item_id,
        Textbook.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="教材不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "已删除"}


# ── 复习统计 ────────────────────────────────────────────────────


@router.get("/review-stats")
def list_review_stats(
    date: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取复习统计"""
    query = db.query(ReviewStat).filter(ReviewStat.user_id == current_user.id)
    if date:
        try:
            td = datetime.strptime(date, "%Y-%m-%d").date()
            query = query.filter(ReviewStat.date == td)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误")
    if from_date:
        try:
            fd = datetime.strptime(from_date, "%Y-%m-%d").date()
            query = query.filter(ReviewStat.date >= fd)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误")
    if to_date:
        try:
            ed = datetime.strptime(to_date, "%Y-%m-%d").date()
            query = query.filter(ReviewStat.date <= ed)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误")
    items = query.order_by(ReviewStat.date.desc()).all()
    return {"code": 200, "data": [_dump_review_stat(r) for r in items]}


@router.post("/review-stats")
def create_review_stat(
    data: ReviewStatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建/更新复习统计（按日期 upsert）"""
    try:
        stat_date = datetime.strptime(data.date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误 YYYY-MM-DD")
    existing = db.query(ReviewStat).filter(
        ReviewStat.user_id == current_user.id,
        ReviewStat.date == stat_date,
    ).first()
    if existing:
        for k, v in data.model_dump(exclude_unset=True).items():
            if k == "date":
                continue
            setattr(existing, k, v)
        db.commit()
        db.refresh(existing)
        item = existing
    else:
        item = ReviewStat(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            date=stat_date,
            new_words=data.new_words or 0,
            review_words=data.review_words or 0,
            study_minutes=data.study_minutes or 0,
            note=data.note,
            efficiency=data.efficiency,
        )
        db.add(item)
        db.commit()
        db.refresh(item)
    return {"code": 200, "message": "复习统计已保存", "data": _dump_review_stat(item)}


@router.put("/review-stats/{item_id}")
def update_review_stat(
    item_id: str,
    data: ReviewStatUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新复习统计"""
    item = db.query(ReviewStat).filter(
        ReviewStat.id == item_id,
        ReviewStat.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="记录不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "已更新", "data": _dump_review_stat(item)}


@router.delete("/review-stats/{item_id}")
def delete_review_stat(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除复习统计"""
    item = db.query(ReviewStat).filter(
        ReviewStat.id == item_id,
        ReviewStat.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="记录不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "已删除"}


# ── 长期规划 ────────────────────────────────────────────────────


@router.get("/plans")
def list_plans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取长期规划列表"""
    items = db.query(LongTermPlan).filter(
        LongTermPlan.user_id == current_user.id,
    ).order_by(LongTermPlan.start_date, LongTermPlan.created_at).all()
    return {"code": 200, "data": [_dump_plan(p) for p in items]}


@router.post("/plans")
def create_plan(
    data: LongTermPlanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建长期规划"""
    start_date = end_date = None
    if data.start_date:
        try:
            start_date = datetime.strptime(data.start_date, "%Y-%m-%d").date()
        except ValueError:
            pass
    if data.end_date:
        try:
            end_date = datetime.strptime(data.end_date, "%Y-%m-%d").date()
        except ValueError:
            pass
    item = LongTermPlan(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        milestone=data.milestone,
        subject_id=data.subject_id,
        start_date=start_date,
        end_date=end_date,
        status=data.status or "未开始",
        priority=data.priority or "中",
        note=data.note,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "规划已创建", "data": _dump_plan(item)}


@router.put("/plans/{item_id}")
def update_plan(
    item_id: str,
    data: LongTermPlanUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新长期规划"""
    item = db.query(LongTermPlan).filter(
        LongTermPlan.id == item_id,
        LongTermPlan.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="规划不存在")
    update_dict = data.model_dump(exclude_unset=True)
    if "start_date" in update_dict and update_dict["start_date"]:
        try:
            update_dict["start_date"] = datetime.strptime(update_dict["start_date"], "%Y-%m-%d").date()
        except ValueError:
            del update_dict["start_date"]
    if "end_date" in update_dict and update_dict["end_date"]:
        try:
            update_dict["end_date"] = datetime.strptime(update_dict["end_date"], "%Y-%m-%d").date()
        except ValueError:
            del update_dict["end_date"]
    for k, v in update_dict.items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "已更新", "data": _dump_plan(item)}


@router.delete("/plans/{item_id}")
def delete_plan(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除长期规划"""
    item = db.query(LongTermPlan).filter(
        LongTermPlan.id == item_id,
        LongTermPlan.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="规划不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "已删除"}


# ── 考前冲刺 ────────────────────────────────────────────────────


@router.get("/sprints")
def list_sprints(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取冲刺目标列表"""
    items = db.query(SprintGoal).filter(
        SprintGoal.user_id == current_user.id,
    ).order_by(SprintGoal.sort_order, SprintGoal.created_at).all()
    return {"code": 200, "data": [_dump_sprint(s) for s in items]}


@router.post("/sprints")
def create_sprint(
    data: SprintGoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建冲刺目标"""
    item = SprintGoal(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        content=data.content,
        note=data.note,
        sort_order=data.sort_order or 0,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "冲刺目标已创建", "data": _dump_sprint(item)}


@router.put("/sprints/{item_id}")
def update_sprint(
    item_id: str,
    data: SprintGoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新冲刺目标"""
    item = db.query(SprintGoal).filter(
        SprintGoal.id == item_id,
        SprintGoal.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="目标不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return {"code": 200, "message": "已更新", "data": _dump_sprint(item)}


@router.delete("/sprints/{item_id}")
def delete_sprint(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除冲刺目标"""
    item = db.query(SprintGoal).filter(
        SprintGoal.id == item_id,
        SprintGoal.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="目标不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "已删除"}
