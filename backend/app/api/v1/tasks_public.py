"""每日任务外部 API（API Key 认证） + OpenAPI 规范"""
import uuid
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Literal, Optional, List
from fastapi import APIRouter, Depends, Query, HTTPException, Header
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.api_key import ApiKey
from app.models.user import User
from app.models.daily_task import DailyTask
from app.models.subject import Subject
from app.models.course import Course
from app.models.course_group import CourseGroup
from app.models.course_chapter import CourseChapter
from app.models.enrollment import CourseEnrollment
from app.models.progress import CourseProgress
from app.models.daily_schedule import DailySchedule
from app.models.textbook import Textbook
from app.models.review_stat import ReviewStat
from app.models.long_term_plan import LongTermPlan
from app.models.sprint_goal import SprintGoal
from app.services.daily_task_service import (
    apply_task_status,
    parse_task_date,
    parse_task_datetime,
    resolve_task_binding,
    resolve_task_schedule,
)
from app.services.learning_analytics_service import build_learning_analytics

from app.schemas.study_extras import (
    ScheduleCreate, ScheduleUpdate,
    TextbookCreate, TextbookUpdate,
    ReviewStatCreate, ReviewStatUpdate,
    LongTermPlanCreate, LongTermPlanUpdate,
    SprintGoalCreate, SprintGoalUpdate,
)

router = APIRouter(prefix="/public", tags=["外部公开 API"])


# ── API Key 认证依赖 ─────────────────────────────────────────────

def verify_api_key(
    x_api_key: str = Header(..., alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> User:
    """通过 X-API-Key header 验证外部请求"""
    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()
    record = db.query(ApiKey).filter(
        ApiKey.key_hash == key_hash,
        ApiKey.is_active == True,
    ).first()

    if not record:
        raise HTTPException(status_code=401, detail="API Key 无效或已禁用")

    # 更新最后使用时间
    record.last_used_at = datetime.now(timezone.utc)
    db.commit()

    user = db.query(User).filter(User.id == record.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="用户不存在或已禁用")

    return user


# ── Request / Response Schemas ───────────────────────────────────

class PublicTaskCreate(BaseModel):
    """外部创建任务"""
    date: str  # YYYY-MM-DD
    content: str = Field(min_length=1, max_length=2000)
    task_type: Literal["video_task", "generic"] = "video_task"
    priority: Literal["高", "中", "低"] = "中"
    subject_id: Optional[str] = None
    course_id: Optional[str] = None
    chapter_id: Optional[str] = None
    estimated_minutes: int = Field(default=0, ge=0, le=1440)
    planned_start_at: Optional[str] = None
    planned_end_at: Optional[str] = None


class PublicTaskBatchCreate(BaseModel):
    """外部批量创建"""
    tasks: List[PublicTaskCreate]


class PublicTaskUpdate(BaseModel):
    content: Optional[str] = Field(default=None, min_length=1, max_length=2000)
    task_type: Optional[Literal["video_task", "generic"]] = None
    priority: Optional[Literal["高", "中", "低"]] = None
    subject_id: Optional[str] = None
    course_id: Optional[str] = None
    chapter_id: Optional[str] = None
    estimated_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    actual_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    planned_start_at: Optional[str] = None
    planned_end_at: Optional[str] = None
    status: Optional[Literal["未开始", "进行中", "已完成"]] = None
    completion_quality: Optional[Literal["仓促", "正好", "轻松"]] = None


class PublicTaskComplete(BaseModel):
    """外部完成任务"""
    completion_quality: Optional[Literal["仓促", "正好", "轻松"]] = None
    actual_minutes: Optional[int] = Field(default=None, ge=0, le=1440)


class PublicTaskResponse(BaseModel):
    """外部任务响应"""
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
    status: str
    created_at: Optional[str] = None


# ── 任务 CRUD ─────────────────────────────────────────────────────

def _fmt_task(t: DailyTask) -> dict:
    sub_name = t.subject.name if t.subject else None
    course_name = t.course.name if t.course else None
    chapter_name = t.chapter.name if hasattr(t, 'chapter') and t.chapter else None
    return {
        "id": t.id,
        "date": t.date.isoformat() if t.date else "",
        "content": t.content,
        "task_type": t.task_type or "video_task",
        "priority": t.priority,
        "subject_id": t.subject_id,
        "subject_name": sub_name,
        "course_id": t.course_id,
        "course_name": course_name,
        "chapter_id": t.chapter_id,
        "chapter_name": chapter_name,
        "estimated_minutes": t.estimated_minutes or 0,
        "actual_minutes": t.actual_minutes or 0,
        "status": t.status,
        "completion_quality": t.completion_quality,
        "planned_start_at": t.planned_start_at.isoformat() if t.planned_start_at else None,
        "planned_end_at": t.planned_end_at.isoformat() if t.planned_end_at else None,
        "actual_start_at": t.actual_start_at.isoformat() if t.actual_start_at else None,
        "actual_end_at": t.actual_end_at.isoformat() if t.actual_end_at else None,
        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        "created_at": t.created_at.isoformat() if t.created_at else None,
    }


@router.post("/tasks")
def public_create_task(
    data: PublicTaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """外部创建任务"""
    try:
        task_date = parse_task_date(data.date)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD")

    planned_start, planned_end, estimated_minutes = resolve_task_schedule(
        parse_task_datetime(data.planned_start_at, "计划开始时间"),
        parse_task_datetime(data.planned_end_at, "预计完成时间"),
        data.estimated_minutes,
    )

    subject_id, course_id, chapter_id = resolve_task_binding(
        db,
        data.task_type or "video_task",
        data.subject_id,
        data.course_id,
        data.chapter_id,
    )

    task = DailyTask(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        date=task_date,
        content=data.content.strip(),
        task_type=data.task_type or "video_task",
        priority=data.priority or "中",
        subject_id=subject_id,
        course_id=course_id,
        chapter_id=chapter_id,
        estimated_minutes=estimated_minutes,
        planned_start_at=planned_start,
        planned_end_at=planned_end,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    return {"code": 200, "message": "任务创建成功", "data": _fmt_task(task)}


@router.post("/tasks/batch")
def public_batch_create(
    data: PublicTaskBatchCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """外部批量创建任务"""
    created = []
    for item in data.tasks:
        try:
            task_date = parse_task_date(item.date)
        except ValueError:
            continue

        subject_id, course_id, chapter_id = resolve_task_binding(
            db,
            item.task_type or "video_task",
            item.subject_id,
            item.course_id,
            item.chapter_id,
        )
        planned_start, planned_end, estimated_minutes = resolve_task_schedule(
            parse_task_datetime(item.planned_start_at, "计划开始时间"),
            parse_task_datetime(item.planned_end_at, "预计完成时间"),
            item.estimated_minutes,
        )

        task = DailyTask(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            date=task_date,
            content=item.content.strip(),
            task_type=item.task_type or "video_task",
            priority=item.priority or "中",
            subject_id=subject_id,
            course_id=course_id,
            chapter_id=chapter_id,
            estimated_minutes=estimated_minutes,
            planned_start_at=planned_start,
            planned_end_at=planned_end,
        )
        db.add(task)
        created.append(task)

    db.commit()
    for t in created:
        db.refresh(t)

    return {
        "code": 200,
        "message": f"已创建 {len(created)} 个任务",
        "data": [_fmt_task(t) for t in created],
    }


@router.get("/tasks")
def public_list_tasks(
    date_str: Optional[str] = Query(None, alias="date"),
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """外部查询任务列表（只读）"""
    query = db.query(DailyTask).filter(DailyTask.user_id == current_user.id)

    if date_str:
        try:
            td = parse_task_date(date_str)
            query = query.filter(DailyTask.date == td)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误")

    if from_date:
        try:
            fd = parse_task_date(from_date)
            query = query.filter(DailyTask.date >= fd)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误")

    if to_date:
        try:
            td = parse_task_date(to_date)
            query = query.filter(DailyTask.date <= td)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误")

    query = query.options(
        joinedload(DailyTask.subject),
        joinedload(DailyTask.course),
        joinedload(DailyTask.chapter),
    )

    tasks = query.order_by(DailyTask.date, DailyTask.sort_order).all()
    return {"code": 200, "data": [_fmt_task(t) for t in tasks]}


@router.get("/tasks/{task_id}")
def public_get_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    task = db.query(DailyTask).filter(
        DailyTask.id == task_id,
        DailyTask.user_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"code": 200, "data": _fmt_task(task)}


@router.patch("/tasks/{task_id}")
def public_update_task(
    task_id: str,
    data: PublicTaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    task = db.query(DailyTask).filter(
        DailyTask.id == task_id,
        DailyTask.user_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    fields_set = data.model_fields_set
    task_type = data.task_type if "task_type" in fields_set else task.task_type
    subject_id = data.subject_id if "subject_id" in fields_set else task.subject_id
    course_id = data.course_id if "course_id" in fields_set else task.course_id
    chapter_id = data.chapter_id if "chapter_id" in fields_set else task.chapter_id
    task.subject_id, task.course_id, task.chapter_id = resolve_task_binding(
        db, task_type, subject_id, course_id, chapter_id
    )
    task.task_type = task_type
    if data.content is not None:
        task.content = data.content.strip()
    if data.priority is not None:
        task.priority = data.priority

    estimated = data.estimated_minutes if data.estimated_minutes is not None else task.estimated_minutes
    planned_start = (
        parse_task_datetime(data.planned_start_at, "计划开始时间")
        if "planned_start_at" in fields_set else task.planned_start_at
    )
    planned_end = (
        parse_task_datetime(data.planned_end_at, "预计完成时间")
        if "planned_end_at" in fields_set else task.planned_end_at
    )
    task.planned_start_at, task.planned_end_at, task.estimated_minutes = resolve_task_schedule(
        planned_start, planned_end, estimated or 0
    )
    if data.status is not None:
        apply_task_status(
            task, data.status, data.completion_quality, data.actual_minutes
        )
    elif data.actual_minutes is not None:
        task.actual_minutes = data.actual_minutes

    db.commit()
    db.refresh(task)
    return {"code": 200, "message": "任务已更新", "data": _fmt_task(task)}


@router.delete("/tasks/{task_id}")
def public_delete_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    task = db.query(DailyTask).filter(
        DailyTask.id == task_id,
        DailyTask.user_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    db.query(DailyTask).filter(
        DailyTask.parent_id == task.id,
        DailyTask.user_id == current_user.id,
    ).delete()
    db.delete(task)
    db.commit()
    return {"code": 200, "message": "任务已删除"}


@router.get("/subjects")
def public_list_subjects(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """外部查询学科列表"""
    subjects = db.query(Subject).order_by(Subject.sort_order, Subject.name).all()
    return {
        "code": 200,
        "data": {
            "items": [
                {"id": s.id, "name": s.name, "description": s.description}
                for s in subjects
            ],
            "total": len(subjects),
        }
    }


# ── 选课 / 课程组 ────────────────────────────────────────────────

def _fmt_course(course: Course, user_id: str, db: Session) -> dict:
    """格式化课程信息（含进度、章节数）"""
    chapter_count = db.query(CourseChapter).filter(
        CourseChapter.course_id == course.id
    ).count()
    progress = db.query(CourseProgress).filter(
        CourseProgress.user_id == user_id,
        CourseProgress.course_id == course.id,
    ).order_by(CourseProgress.last_played_at.desc().nullslast()).first()
    group_name = None
    if course.course_group_id:
        group = db.query(CourseGroup).filter(CourseGroup.id == course.course_group_id).first()
        if group:
            group_name = group.name
    return {
        "id": course.id,
        "name": course.name,
        "description": course.description,
        "cover_image": course.cover_image,
        "course_group_id": course.course_group_id,
        "group_name": group_name,
        "chapter_count": chapter_count,
        "progress_percent": round(progress.progress_percent, 1) if progress else 0,
        "is_completed": progress.is_completed if progress else False,
    }


@router.get("/courses")
def public_list_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """获取当前用户的选课列表（含学习进度）"""
    enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.id,
    ).order_by(CourseEnrollment.created_at.desc()).all()

    results = []
    for e in enrollments:
        course = db.query(Course).filter(
            Course.id == e.course_id,
            Course.is_deleted == False,
        ).first()
        if not course:
            continue
        results.append(_fmt_course(course, current_user.id, db))

    return {"code": 200, "data": results}


@router.get("/course-groups")
def public_list_course_groups(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """获取所有课程组（含组内课程列表）"""
    groups = db.query(CourseGroup).filter(
        CourseGroup.is_active == True,
    ).order_by(CourseGroup.sort_order, CourseGroup.name).all()

    result = []
    for g in groups:
        courses = db.query(Course).filter(
            Course.course_group_id == g.id,
            Course.is_deleted == False,
        ).order_by(Course.sort_order, Course.name).all()
        result.append({
            "id": g.id,
            "name": g.name,
            "description": g.description,
            "cover_image": g.cover_image,
            "course_count": len(courses),
            "courses": [
                {
                    "id": c.id,
                    "name": c.name,
                    "cover_image": c.cover_image,
                    "duration": c.duration or 0,
                    "chapter_count": db.query(CourseChapter).filter(
                        CourseChapter.course_id == c.id
                    ).count(),
                }
                for c in courses
            ],
        })

    return {"code": 200, "data": result}


# ── 章节/视频列表（带进度） ──────────────────────────────────────

@router.get("/chapters")
def public_list_chapters(
    course_id: str = Query(...),
    unfinished_first: bool = Query(False, alias="unfinished_first"),
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """获取指定课程的章节（视频）列表，含学习进度"""
    chapters = (
        db.query(CourseChapter)
        .filter(CourseChapter.course_id == course_id)
        .order_by(CourseChapter.sort_order)
        .all()
    )
    result = []
    for ch in chapters:
        prog = db.query(CourseProgress).filter(
            CourseProgress.user_id == current_user.id,
            CourseProgress.chapter_id == ch.id,
        ).first()
        result.append({
            "id": ch.id,
            "name": ch.name,
            "duration": ch.duration or 0,
            "is_completed": prog.is_completed if prog else False,
            "progress_percent": round(prog.progress_percent, 1) if prog else 0,
        })

    if unfinished_first:
        result.sort(key=lambda x: (x["is_completed"], x["name"]))

    return {"code": 200, "data": result}


# ── 任务完成 ──────────────────────────────────────────────────────

@router.patch("/tasks/{task_id}/complete")
def public_complete_task(
    task_id: str,
    data: PublicTaskComplete,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """将任务标记为已完成"""
    task = db.query(DailyTask).filter(
        DailyTask.id == task_id,
        DailyTask.user_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    apply_task_status(
        task,
        "已完成",
        completion_quality=data.completion_quality,
        actual_minutes=data.actual_minutes,
    )

    db.commit()
    db.refresh(task)
    return {"code": 200, "message": "任务已完成", "data": _fmt_task(task)}


@router.get("/analytics")
def public_learning_analytics(
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    from app.services.daily_task_service import local_today

    end = parse_task_date(to_date) if to_date else local_today()
    start = parse_task_date(from_date) if from_date else end - timedelta(days=13)
    if start > end:
        raise HTTPException(status_code=400, detail="开始日期不能晚于结束日期")
    if (end - start).days > 366:
        raise HTTPException(status_code=400, detail="统计范围不能超过 367 天")
    return {"code": 200, "data": build_learning_analytics(db, current_user.id, start, end)}


# ── 作息表 ──────────────────────────────────────────────────────


@router.get("/schedules")
def public_list_schedules(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """获取作息表列表"""
    items = db.query(DailySchedule).filter(
        DailySchedule.user_id == current_user.id,
    ).order_by(DailySchedule.sort_order, DailySchedule.time_slot).all()
    return {
        "code": 200,
        "data": [
            {
                "id": s.id,
                "time_slot": s.time_slot,
                "activity": s.activity,
                "duration_hours": s.duration_hours or 0,
                "note": s.note,
                "tag": s.tag,
                "sort_order": s.sort_order,
            }
            for s in items
        ],
    }


@router.post("/schedules")
def public_create_schedule(
    data: ScheduleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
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
    return {
        "code": 200,
        "message": "作息表条目已创建",
        "data": {
            "id": item.id,
            "time_slot": item.time_slot,
            "activity": item.activity,
            "duration_hours": item.duration_hours or 0,
            "note": item.note,
            "tag": item.tag,
            "sort_order": item.sort_order,
        },
    }


@router.patch("/schedules/{schedule_id}")
def public_update_schedule(
    schedule_id: str,
    data: ScheduleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """更新作息表条目"""
    item = db.query(DailySchedule).filter(
        DailySchedule.id == schedule_id,
        DailySchedule.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="作息表条目不存在")
    for key, val in data.model_dump(exclude_unset=True).items():
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return {
        "code": 200,
        "message": "作息表条目已更新",
        "data": {
            "id": item.id,
            "time_slot": item.time_slot,
            "activity": item.activity,
            "duration_hours": item.duration_hours or 0,
            "note": item.note,
            "tag": item.tag,
            "sort_order": item.sort_order,
        },
    }


@router.delete("/schedules/{schedule_id}")
def public_delete_schedule(
    schedule_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """删除作息表条目"""
    item = db.query(DailySchedule).filter(
        DailySchedule.id == schedule_id,
        DailySchedule.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="作息表条目不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "作息表条目已删除"}


# ── 书本 ────────────────────────────────────────────────────────


@router.get("/textbooks")
def public_list_textbooks(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """获取参考教材列表"""
    items = db.query(Textbook).filter(
        Textbook.user_id == current_user.id,
    ).order_by(Textbook.sort_order, Textbook.book_name).all()
    return {
        "code": 200,
        "data": [
            {
                "id": t.id,
                "teacher": t.teacher,
                "book_name": t.book_name,
                "subject_id": t.subject_id,
                "subject_name": t.subject.name if t.subject else None,
                "note": t.note,
                "sort_order": t.sort_order,
            }
            for t in items
        ],
    }


@router.post("/textbooks")
def public_create_textbook(
    data: TextbookCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """添加参考教材"""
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
    return {
        "code": 200,
        "message": "教材已添加",
        "data": {
            "id": item.id,
            "teacher": item.teacher,
            "book_name": item.book_name,
            "subject_id": item.subject_id,
            "subject_name": item.subject.name if item.subject else None,
            "note": item.note,
            "sort_order": item.sort_order,
        },
    }


@router.patch("/textbooks/{textbook_id}")
def public_update_textbook(
    textbook_id: str,
    data: TextbookUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """更新参考教材"""
    item = db.query(Textbook).filter(
        Textbook.id == textbook_id,
        Textbook.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="教材不存在")
    for key, val in data.model_dump(exclude_unset=True).items():
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return {
        "code": 200,
        "message": "教材已更新",
        "data": {
            "id": item.id,
            "teacher": item.teacher,
            "book_name": item.book_name,
            "subject_id": item.subject_id,
            "subject_name": item.subject.name if item.subject else None,
            "note": item.note,
            "sort_order": item.sort_order,
        },
    }


@router.delete("/textbooks/{textbook_id}")
def public_delete_textbook(
    textbook_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """删除参考教材"""
    item = db.query(Textbook).filter(
        Textbook.id == textbook_id,
        Textbook.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="教材不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "教材已删除"}


# ── 复习统计 ────────────────────────────────────────────────────


@router.get("/review-stats")
def public_list_review_stats(
    date: Optional[str] = Query(None, alias="date"),
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """获取复习统计（可按日期筛选）"""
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
    return {
        "code": 200,
        "data": [
            {
                "id": r.id,
                "date": r.date.isoformat(),
                "new_words": r.new_words or 0,
                "review_words": r.review_words or 0,
                "study_minutes": r.study_minutes or 0,
                "note": r.note,
                "efficiency": r.efficiency,
            }
            for r in items
        ],
    }


@router.post("/review-stats")
def public_create_review_stat(
    data: ReviewStatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """创建/更新复习统计（按日期自动 upsert）"""
    try:
        stat_date = datetime.strptime(data.date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD")
    existing = db.query(ReviewStat).filter(
        ReviewStat.user_id == current_user.id,
        ReviewStat.date == stat_date,
    ).first()
    if existing:
        if data.new_words is not None:
            existing.new_words = data.new_words
        if data.review_words is not None:
            existing.review_words = data.review_words
        if data.study_minutes is not None:
            existing.study_minutes = data.study_minutes
        if data.note is not None:
            existing.note = data.note
        if data.efficiency is not None:
            existing.efficiency = data.efficiency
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
    return {
        "code": 200,
        "message": "复习统计已保存",
        "data": {
            "id": item.id,
            "date": item.date.isoformat(),
            "new_words": item.new_words or 0,
            "review_words": item.review_words or 0,
            "study_minutes": item.study_minutes or 0,
            "note": item.note,
            "efficiency": item.efficiency,
        },
    }


@router.patch("/review-stats/{stat_id}")
def public_update_review_stat(
    stat_id: str,
    data: ReviewStatUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """更新复习统计"""
    item = db.query(ReviewStat).filter(
        ReviewStat.id == stat_id,
        ReviewStat.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="复习统计不存在")
    for key, val in data.model_dump(exclude_unset=True).items():
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return {
        "code": 200,
        "message": "复习统计已更新",
        "data": {
            "id": item.id,
            "date": item.date.isoformat(),
            "new_words": item.new_words or 0,
            "review_words": item.review_words or 0,
            "study_minutes": item.study_minutes or 0,
            "note": item.note,
            "efficiency": item.efficiency,
        },
    }


@router.delete("/review-stats/{stat_id}")
def public_delete_review_stat(
    stat_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """删除复习统计"""
    item = db.query(ReviewStat).filter(
        ReviewStat.id == stat_id,
        ReviewStat.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="复习统计不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "复习统计已删除"}


# ── 长期规划（甘特图）────────────────────────────────────────────


@router.get("/plans")
def public_list_plans(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """获取长期规划列表"""
    items = db.query(LongTermPlan).filter(
        LongTermPlan.user_id == current_user.id,
    ).order_by(LongTermPlan.start_date, LongTermPlan.created_at).all()
    return {
        "code": 200,
        "data": [
            {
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
            for p in items
        ],
    }


@router.post("/plans")
def public_create_plan(
    data: LongTermPlanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """创建长期规划"""
    start_date = None
    end_date = None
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
    return {
        "code": 200,
        "message": "规划已创建",
        "data": {
            "id": item.id,
            "milestone": item.milestone,
            "subject_id": item.subject_id,
            "subject_name": item.subject.name if item.subject else None,
            "start_date": item.start_date.isoformat() if item.start_date else None,
            "end_date": item.end_date.isoformat() if item.end_date else None,
            "status": item.status,
            "priority": item.priority,
            "note": item.note,
        },
    }


@router.patch("/plans/{plan_id}")
def public_update_plan(
    plan_id: str,
    data: LongTermPlanUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """更新长期规划"""
    item = db.query(LongTermPlan).filter(
        LongTermPlan.id == plan_id,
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
    for key, val in update_dict.items():
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return {
        "code": 200,
        "message": "规划已更新",
        "data": {
            "id": item.id,
            "milestone": item.milestone,
            "subject_id": item.subject_id,
            "subject_name": item.subject.name if item.subject else None,
            "start_date": item.start_date.isoformat() if item.start_date else None,
            "end_date": item.end_date.isoformat() if item.end_date else None,
            "status": item.status,
            "priority": item.priority,
            "note": item.note,
        },
    }


@router.delete("/plans/{plan_id}")
def public_delete_plan(
    plan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """删除长期规划"""
    item = db.query(LongTermPlan).filter(
        LongTermPlan.id == plan_id,
        LongTermPlan.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="规划不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "规划已删除"}


# ── 考前冲刺专项突破 ────────────────────────────────────────────


@router.get("/sprints")
def public_list_sprints(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """获取考前冲刺目标列表"""
    items = db.query(SprintGoal).filter(
        SprintGoal.user_id == current_user.id,
    ).order_by(SprintGoal.sort_order, SprintGoal.created_at).all()
    return {
        "code": 200,
        "data": [
            {
                "id": s.id,
                "content": s.content,
                "note": s.note,
                "sort_order": s.sort_order,
            }
            for s in items
        ],
    }


@router.post("/sprints")
def public_create_sprint(
    data: SprintGoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """创建考前冲刺目标"""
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
    return {
        "code": 200,
        "message": "冲刺目标已创建",
        "data": {
            "id": item.id,
            "content": item.content,
            "note": item.note,
            "sort_order": item.sort_order,
        },
    }


@router.patch("/sprints/{sprint_id}")
def public_update_sprint(
    sprint_id: str,
    data: SprintGoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """更新考前冲刺目标"""
    item = db.query(SprintGoal).filter(
        SprintGoal.id == sprint_id,
        SprintGoal.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="冲刺目标不存在")
    for key, val in data.model_dump(exclude_unset=True).items():
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return {
        "code": 200,
        "message": "冲刺目标已更新",
        "data": {
            "id": item.id,
            "content": item.content,
            "note": item.note,
            "sort_order": item.sort_order,
        },
    }


@router.delete("/sprints/{sprint_id}")
def public_delete_sprint(
    sprint_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key),
):
    """删除考前冲刺目标"""
    item = db.query(SprintGoal).filter(
        SprintGoal.id == sprint_id,
        SprintGoal.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="冲刺目标不存在")
    db.delete(item)
    db.commit()
    return {"code": 200, "message": "冲刺目标已删除"}


# ── OpenAPI 规范 ────────────────────────────────────────────────

OPENAPI_SPEC = {
    "openapi": "3.0.3",
    "info": {
        "title": "iSchool 每日任务外部 API",
        "description": "通过 API Key 认证，提供每日任务管理、课程查询等功能。\n\n## 认证方式\n所有请求需要在 HTTP Header 中携带 `X-API-Key`，值为创建 API Key 时获取的密钥字符串。\n\n示例：`X-API-Key: ischool_a1b2c3d4e5f6...`\n\n## 创建 API Key\n在 iSchool Web 端「每日任务 > API 管理」页面创建。",
        "version": "2.0.0",
    },
    "servers": [
        {"url": "/api/v1/public", "description": "iSchool API Server"},
    ],
    "paths": {
        "/tasks": {
            "get": {
                "summary": "查询任务列表",
                "description": "按日期或日期范围查询任务列表",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "date", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "指定日期 YYYY-MM-DD"},
                    {"name": "from", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "起始日期 YYYY-MM-DD"},
                    {"name": "to", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "结束日期 YYYY-MM-DD"},
                ],
                "responses": {
                    "200": {
                        "description": "任务列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/Task"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            },
            "post": {
                "summary": "创建任务",
                "description": "创建一个新的每日任务",
                "security": [{"ApiKeyAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/CreateTaskRequest"},
                        }
                    },
                },
                "responses": {
                    "200": {
                        "description": "创建成功",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "message": {"type": "string"},
                                        "data": {"$ref": "#/components/schemas/Task"},
                                    },
                                }
                            }
                        },
                    }
                },
            },
        },
        "/tasks/{task_id}/complete": {
            "patch": {
                "summary": "完成任务",
                "description": "将指定任务标记为已完成，可附带完成质量和实际用时",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "task_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "任务 ID"},
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/CompleteTaskRequest"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "任务已完成"},
                    "404": {"description": "任务不存在"},
                },
            }
        },
        "/tasks/batch": {
            "post": {
                "summary": "批量创建任务",
                "description": "一次性创建多个任务",
                "security": [{"ApiKeyAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/BatchCreateRequest"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "批量创建成功"},
                },
            }
        },
        "/courses": {
            "get": {
                "summary": "获取选课列表",
                "description": "获取当前用户的已选课程列表，含每门课程的学习进度（完成百分比、章节数）",
                "security": [{"ApiKeyAuth": []}],
                "responses": {
                    "200": {
                        "description": "选课列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/Course"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            }
        },
        "/course-groups": {
            "get": {
                "summary": "获取课程组",
                "description": "获取所有课程组列表，每组含组内所有课程的基本信息（不包含学习进度）",
                "security": [{"ApiKeyAuth": []}],
                "responses": {
                    "200": {
                        "description": "课程组列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/CourseGroup"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            }
        },
        "/chapters": {
            "get": {
                "summary": "\u67e5\u8be2\u7ae0\u8282\uff08\u89c6\u9891\uff09\u5217\u8868",
                "description": "\u83b7\u53d6\u6307\u5b9a\u8bfe\u7a0b\u4e0b\u7684\u7ae0\u8282\u5217\u8868\uff0c\u542b\u5b66\u4e60\u8fdb\u5ea6\uff0c\u53ef\u9009\u672a\u5b8c\u6210\u6392\u524d\u5217",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "course_id", "in": "query", "required": True, "schema": {"type": "string"}, "description": "\u8bfe\u7a0b ID"},
                    {"name": "unfinished_first", "in": "query", "schema": {"type": "boolean", "default": False}, "description": "\u662f\u5426\u672a\u5b8c\u6210\u6392\u524d\u5217"},
                ],
                "responses": {
                    "200": {
                        "description": "\u7ae0\u8282\u5217\u8868",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/Chapter"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            }
        },
        "/subjects": {
            "get": {
                "summary": "\u67e5\u8be2\u5b66\u79d1\u5217\u8868",
                "description": "\u83b7\u53d6\u53ef\u7528\u7684\u5b66\u79d1\u5217\u8868",
                "security": [{"ApiKeyAuth": []}],
                "responses": {
                    "200": {
                        "description": "学科列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "object",
                                            "properties": {
                                                "items": {
                                                    "type": "array",
                                                    "items": {"$ref": "#/components/schemas/Subject"},
                                                },
                                                "total": {"type": "integer"},
                                            },
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            }
        },
        "/schedules": {
            "get": {
                "summary": "查询作息表",
                "description": "获取所有作息表条目，按 sort_order 和 time_slot 排序",
                "security": [{"ApiKeyAuth": []}],
                "responses": {
                    "200": {
                        "description": "作息表列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/Schedule"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            },
            "post": {
                "summary": "创建作息表条目",
                "description": "添加新的作息表条目",
                "security": [{"ApiKeyAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/ScheduleCreate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "创建成功"},
                },
            },
        },
        "/schedules/{schedule_id}": {
            "patch": {
                "summary": "更新作息表条目",
                "description": "更新指定作息表条目",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "schedule_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "作息表条目 ID"},
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/ScheduleUpdate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "更新成功"},
                    "404": {"description": "条目不存在"},
                },
            },
            "delete": {
                "summary": "删除作息表条目",
                "description": "删除指定作息表条目",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "schedule_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "作息表条目 ID"},
                ],
                "responses": {
                    "200": {"description": "删除成功"},
                    "404": {"description": "条目不存在"},
                },
            },
        },
        "/textbooks": {
            "get": {
                "summary": "查询参考教材",
                "description": "获取所有参考教材列表",
                "security": [{"ApiKeyAuth": []}],
                "responses": {
                    "200": {
                        "description": "教材列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/Textbook"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            },
            "post": {
                "summary": "添加参考教材",
                "description": "添加新的参考教材",
                "security": [{"ApiKeyAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/TextbookCreate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "添加成功"},
                },
            },
        },
        "/textbooks/{textbook_id}": {
            "patch": {
                "summary": "更新参考教材",
                "description": "更新指定参考教材信息",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "textbook_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "教材 ID"},
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/TextbookUpdate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "更新成功"},
                    "404": {"description": "教材不存在"},
                },
            },
            "delete": {
                "summary": "删除参考教材",
                "description": "删除指定参考教材",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "textbook_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "教材 ID"},
                ],
                "responses": {
                    "200": {"description": "删除成功"},
                    "404": {"description": "教材不存在"},
                },
            },
        },
        "/review-stats": {
            "get": {
                "summary": "查询复习统计",
                "description": "获取复习统计，可按日期筛选",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "date", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "指定日期"},
                    {"name": "from", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "起始日期"},
                    {"name": "to", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "结束日期"},
                ],
                "responses": {
                    "200": {
                        "description": "复习统计列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/ReviewStat"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            },
            "post": {
                "summary": "创建/更新复习统计",
                "description": "按日期创建或更新复习统计（自动 upsert）",
                "security": [{"ApiKeyAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/ReviewStatCreate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "保存成功"},
                },
            },
        },
        "/review-stats/{stat_id}": {
            "patch": {
                "summary": "更新复习统计",
                "description": "更新指定复习统计记录",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "stat_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "统计记录 ID"},
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/ReviewStatUpdate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "更新成功"},
                    "404": {"description": "记录不存在"},
                },
            },
            "delete": {
                "summary": "删除复习统计",
                "description": "删除指定复习统计记录",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "stat_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "统计记录 ID"},
                ],
                "responses": {
                    "200": {"description": "删除成功"},
                    "404": {"description": "记录不存在"},
                },
            },
        },
        "/plans": {
            "get": {
                "summary": "查询长期规划",
                "description": "获取所有长期规划（甘特图）条目",
                "security": [{"ApiKeyAuth": []}],
                "responses": {
                    "200": {
                        "description": "长期规划列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/LongTermPlan"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            },
            "post": {
                "summary": "创建长期规划",
                "description": "添加新的长期规划里程碑",
                "security": [{"ApiKeyAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/LongTermPlanCreate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "创建成功"},
                },
            },
        },
        "/plans/{plan_id}": {
            "patch": {
                "summary": "更新长期规划",
                "description": "更新指定长期规划条目",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "plan_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "规划 ID"},
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/LongTermPlanUpdate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "更新成功"},
                    "404": {"description": "规划不存在"},
                },
            },
            "delete": {
                "summary": "删除长期规划",
                "description": "删除指定长期规划条目",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "plan_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "规划 ID"},
                ],
                "responses": {
                    "200": {"description": "删除成功"},
                    "404": {"description": "规划不存在"},
                },
            },
        },
        "/sprints": {
            "get": {
                "summary": "查询考前冲刺目标",
                "description": "获取所有考前冲刺专项突破目标",
                "security": [{"ApiKeyAuth": []}],
                "responses": {
                    "200": {
                        "description": "冲刺目标列表",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "integer"},
                                        "data": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/SprintGoal"},
                                        },
                                    },
                                }
                            }
                        },
                    }
                },
            },
            "post": {
                "summary": "创建考前冲刺目标",
                "description": "添加新的冲刺目标",
                "security": [{"ApiKeyAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/SprintGoalCreate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "创建成功"},
                },
            },
        },
        "/sprints/{sprint_id}": {
            "patch": {
                "summary": "更新冲刺目标",
                "description": "更新指定考前冲刺目标",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "sprint_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "冲刺目标 ID"},
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/SprintGoalUpdate"},
                        }
                    },
                },
                "responses": {
                    "200": {"description": "更新成功"},
                    "404": {"description": "目标不存在"},
                },
            },
            "delete": {
                "summary": "删除冲刺目标",
                "description": "删除指定考前冲刺目标",
                "security": [{"ApiKeyAuth": []}],
                "parameters": [
                    {"name": "sprint_id", "in": "path", "required": True, "schema": {"type": "string"}, "description": "冲刺目标 ID"},
                ],
                "responses": {
                    "200": {"description": "删除成功"},
                    "404": {"description": "目标不存在"},
                },
            },
        },
    },
    "components": {
        "securitySchemes": {
            "ApiKeyAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key",
                "description": "输入 API Key 字符串（以 ischool_ 开头）",
            }
        },
        "schemas": {
            "Task": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "任务 ID"},
                    "date": {"type": "string", "format": "date"},
                    "content": {"type": "string"},
                    "task_type": {"type": "string", "enum": ["video_task", "generic"], "default": "video_task"},
                    "priority": {"type": "string", "enum": ["\u9ad8", "\u4e2d", "\u4f4e"]},
                    "subject_name": {"type": "string", "nullable": True},
                    "course_name": {"type": "string", "nullable": True},
                    "chapter_name": {"type": "string", "nullable": True},
                    "estimated_minutes": {"type": "integer"},
                    "status": {"type": "string", "description": "\u672a\u5f00\u59cb/\u8fdb\u884c\u4e2d/\u5df2\u5b8c\u6210"},
                    "created_at": {"type": "string", "format": "date-time", "nullable": True},
                },
            },
            "CreateTaskRequest": {
                "type": "object",
                "required": ["date", "content"],
                "properties": {
                    "date": {"type": "string", "format": "date", "description": "\u65e5\u671f YYYY-MM-DD"},
                    "content": {"type": "string", "description": "\u4efb\u52a1\u5185\u5bb9"},
                    "task_type": {"type": "string", "enum": ["video_task", "generic"], "default": "video_task", "description": "video_task=课程任务 generic=普通任务"},
                    "priority": {"type": "string", "enum": ["\u9ad8", "\u4e2d", "\u4f4e"], "default": "\u4e2d"},
                    "subject_id": {"type": "string", "nullable": True},
                    "course_id": {"type": "string", "nullable": True},
                    "chapter_id": {"type": "string", "nullable": True},
                    "estimated_minutes": {"type": "integer", "default": 0},
                    "planned_start_at": {"type": "string", "format": "date-time", "nullable": True, "description": "\u8ba1\u5212\u5f00\u59cb\u65f6\u95f4"},
                    "planned_end_at": {"type": "string", "format": "date-time", "nullable": True, "description": "\u8ba1\u5212\u7ed3\u675f\u65f6\u95f4"},
                },
            },
            "CompleteTaskRequest": {
                "type": "object",
                "properties": {
                    "completion_quality": {"type": "string", "enum": ["\u4ed3\u4fc3", "\u6b63\u597d", "\u8f7b\u677e"], "nullable": True, "description": "\u5b8c\u6210\u8d28\u91cf"},
                    "actual_minutes": {"type": "integer", "nullable": True, "description": "\u5b9e\u9645\u7528\u65f6\uff08\u5206\u949f\uff09"},
                },
            },
            "BatchCreateRequest": {
                "type": "object",
                "required": ["tasks"],
                "properties": {
                    "tasks": {
                        "type": "array",
                        "items": {"$ref": "#/components/schemas/CreateTaskRequest"},
                    }
                },
            },
            "Subject": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"},
                    "description": {"type": "string", "nullable": True},
                },
            },
            "Course": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"},
                    "description": {"type": "string", "nullable": True},
                    "cover_image": {"type": "string", "nullable": True},
                    "course_group_id": {"type": "string", "nullable": True},
                    "group_name": {"type": "string", "nullable": True},
                    "chapter_count": {"type": "integer"},
                    "progress_percent": {"type": "number"},
                    "is_completed": {"type": "boolean"},
                },
            },
            "CourseGroup": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"},
                    "description": {"type": "string", "nullable": True},
                    "cover_image": {"type": "string", "nullable": True},
                    "course_count": {"type": "integer"},
                    "courses": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "name": {"type": "string"},
                                "cover_image": {"type": "string", "nullable": True},
                                "duration": {"type": "number"},
                                "chapter_count": {"type": "integer"},
                            },
                        },
                    },
                },
            },
            "Schedule": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "time_slot": {"type": "string"},
                    "activity": {"type": "string"},
                    "duration_hours": {"type": "number"},
                    "note": {"type": "string", "nullable": True},
                    "tag": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer"},
                },
            },
            "ScheduleCreate": {
                "type": "object",
                "required": ["time_slot", "activity"],
                "properties": {
                    "time_slot": {"type": "string", "description": "时间段 如 07:00-07:20"},
                    "activity": {"type": "string", "description": "事项"},
                    "duration_hours": {"type": "number", "default": 0},
                    "note": {"type": "string", "nullable": True},
                    "tag": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer", "default": 0},
                },
            },
            "ScheduleUpdate": {
                "type": "object",
                "properties": {
                    "time_slot": {"type": "string", "nullable": True},
                    "activity": {"type": "string", "nullable": True},
                    "duration_hours": {"type": "number", "nullable": True},
                    "note": {"type": "string", "nullable": True},
                    "tag": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer", "nullable": True},
                },
            },
            "Textbook": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "teacher": {"type": "string", "nullable": True},
                    "book_name": {"type": "string"},
                    "subject_id": {"type": "string", "nullable": True},
                    "subject_name": {"type": "string", "nullable": True},
                    "note": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer"},
                },
            },
            "TextbookCreate": {
                "type": "object",
                "required": ["book_name"],
                "properties": {
                    "teacher": {"type": "string", "nullable": True},
                    "book_name": {"type": "string", "description": "书名"},
                    "subject_id": {"type": "string", "nullable": True},
                    "note": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer", "default": 0},
                },
            },
            "TextbookUpdate": {
                "type": "object",
                "properties": {
                    "teacher": {"type": "string", "nullable": True},
                    "book_name": {"type": "string", "nullable": True},
                    "subject_id": {"type": "string", "nullable": True},
                    "note": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer", "nullable": True},
                },
            },
            "Chapter": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "\u7ae0\u8282 ID"},
                    "name": {"type": "string", "description": "\u7ae0\u8282\u540d\u79f0"},
                    "duration": {"type": "number", "description": "\u65f6\u957f\uff08\u79d2\uff09"},
                    "is_completed": {"type": "boolean", "description": "\u662f\u5426\u5df2\u5b66\u5b8c"},
                    "progress_percent": {"type": "number", "description": "\u8fdb\u5ea6\u767e\u5206\u6bd4"},
                },
            },
            "ReviewStat": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "date": {"type": "string", "format": "date"},
                    "new_words": {"type": "integer"},
                    "review_words": {"type": "integer"},
                    "study_minutes": {"type": "integer"},
                    "note": {"type": "string", "nullable": True},
                    "efficiency": {"type": "number", "nullable": True},
                },
            },
            "ReviewStatCreate": {
                "type": "object",
                "required": ["date"],
                "properties": {
                    "date": {"type": "string", "format": "date", "description": "日期 YYYY-MM-DD"},
                    "new_words": {"type": "integer", "default": 0},
                    "review_words": {"type": "integer", "default": 0},
                    "study_minutes": {"type": "integer", "default": 0},
                    "note": {"type": "string", "nullable": True},
                    "efficiency": {"type": "number", "nullable": True},
                },
            },
            "ReviewStatUpdate": {
                "type": "object",
                "properties": {
                    "new_words": {"type": "integer", "nullable": True},
                    "review_words": {"type": "integer", "nullable": True},
                    "study_minutes": {"type": "integer", "nullable": True},
                    "note": {"type": "string", "nullable": True},
                    "efficiency": {"type": "number", "nullable": True},
                },
            },
            "LongTermPlan": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "milestone": {"type": "string"},
                    "subject_id": {"type": "string", "nullable": True},
                    "subject_name": {"type": "string", "nullable": True},
                    "start_date": {"type": "string", "format": "date", "nullable": True},
                    "end_date": {"type": "string", "format": "date", "nullable": True},
                    "status": {"type": "string"},
                    "priority": {"type": "string"},
                    "note": {"type": "string", "nullable": True},
                },
            },
            "LongTermPlanCreate": {
                "type": "object",
                "required": ["milestone"],
                "properties": {
                    "milestone": {"type": "string", "description": "里程碑名称"},
                    "subject_id": {"type": "string", "nullable": True},
                    "start_date": {"type": "string", "format": "date", "nullable": True},
                    "end_date": {"type": "string", "format": "date", "nullable": True},
                    "status": {"type": "string", "default": "未开始"},
                    "priority": {"type": "string", "default": "中"},
                    "note": {"type": "string", "nullable": True},
                },
            },
            "LongTermPlanUpdate": {
                "type": "object",
                "properties": {
                    "milestone": {"type": "string", "nullable": True},
                    "subject_id": {"type": "string", "nullable": True},
                    "start_date": {"type": "string", "format": "date", "nullable": True},
                    "end_date": {"type": "string", "format": "date", "nullable": True},
                    "status": {"type": "string", "nullable": True},
                    "priority": {"type": "string", "nullable": True},
                    "note": {"type": "string", "nullable": True},
                },
            },
            "SprintGoal": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "content": {"type": "string"},
                    "note": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer"},
                },
            },
            "SprintGoalCreate": {
                "type": "object",
                "required": ["content"],
                "properties": {
                    "content": {"type": "string", "description": "冲刺内容"},
                    "note": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer", "default": 0},
                },
            },
            "SprintGoalUpdate": {
                "type": "object",
                "properties": {
                    "content": {"type": "string", "nullable": True},
                    "note": {"type": "string", "nullable": True},
                    "sort_order": {"type": "integer", "nullable": True},
                },
            },
        },
    },
}


@router.get("/openapi.json")
def get_openapi_spec():
    """Generate an up-to-date OpenAPI document for third-party agents."""
    from fastapi.openapi.utils import get_openapi

    public_routes = [
        route for route in router.routes
        if getattr(route, "path", "") != "/public/openapi.json"
    ]
    spec = get_openapi(
        title="iSchool Agent API",
        version="2.0.0",
        description="API Key authenticated task, course and learning analytics API.",
        routes=public_routes,
    )
    spec["paths"] = {
        path.removeprefix("/public") or "/": value
        for path, value in spec.get("paths", {}).items()
    }
    spec["servers"] = [{"url": "/api/v1/public"}]
    return spec
