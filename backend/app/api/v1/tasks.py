"""每日任务 API 路由（内部，Bearer Token 认证）"""
import uuid
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import case, func

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.daily_task import DailyTask
from app.models.subject import Subject
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.models.course_group import CourseGroup
from app.models.textbook import Textbook
from app.models.progress import CourseProgress
from app.models.enrollment import CourseEnrollment
from app.services.daily_task_service import (
    apply_task_status,
    normalize_datetime,
    parse_task_date,
    parse_task_datetime,
    resolve_task_binding,
    resolve_task_schedule,
)
from app.services.learning_analytics_service import build_learning_analytics
from app.schemas.daily_task import (
    DailyTaskCreate, DailyTaskUpdate, DailyTaskStatusUpdate,
    DailyTaskReorder, DailyTaskResponse, DailyTaskListResponse,
    DailyCheckinResponse,
)
from app.schemas.api_key import (
    ApiKeyCreate, ApiKeyCreatedResponse, ApiKeyResponse, ApiKeyListResponse,
)
from app.models.api_key import ApiKey
import hashlib
import secrets

router = APIRouter(prefix="/tasks", tags=["每日任务"])


# ── Helper: 构建响应 ──────────────────────────────────────────────

def _task_to_dict(t: DailyTask) -> dict:
    """将 DailyTask ORM 对象转为 dict（含关联名称）"""
    subject_name = None
    course_name = None
    chapter_name = None
    if t.subject_id:
        sub = t.subject if hasattr(t, 'subject') and t.subject else None
        if sub:
            subject_name = sub.name
    if t.course_id:
        course = t.course if hasattr(t, 'course') and t.course else None
        if course:
            course_name = course.name
    if t.chapter_id:
        ch = t.chapter if hasattr(t, 'chapter') and t.chapter else None
        if ch:
            chapter_name = ch.name

    def _fmt(dt):
        return dt.isoformat() if dt else None

    # 计算是否超时
    is_overtime = None
    if t.status == "已完成" and t.planned_end_at and (t.actual_end_at or t.completed_at):
        end = normalize_datetime(t.actual_end_at or t.completed_at)
        planned_end = normalize_datetime(t.planned_end_at)
        is_overtime = bool(end and planned_end and end > planned_end)

    return {
        "id": t.id,
        "date": t.date.isoformat() if t.date else "",
        "content": t.content,
        "task_type": t.task_type or "video_task",
        "priority": t.priority,
        "subject_id": t.subject_id,
        "subject_name": subject_name,
        "course_id": t.course_id,
        "course_name": course_name,
        "chapter_id": t.chapter_id,
        "chapter_name": chapter_name,
        "estimated_minutes": t.estimated_minutes or 0,
        "actual_minutes": t.actual_minutes or 0,
        "status": t.status,
        "completion_quality": t.completion_quality,
        "is_overtime": is_overtime,
        "sort_order": t.sort_order or 0,
        "parent_id": t.parent_id,
        "planned_start_at": _fmt(t.planned_start_at),
        "planned_end_at": _fmt(t.planned_end_at),
        "actual_start_at": _fmt(t.actual_start_at),
        "actual_end_at": _fmt(t.actual_end_at),
        "completed_at": _fmt(t.completed_at),
        "notes": t.notes,
        "study_record": t.study_record,
        "created_at": _fmt(t.created_at),
        "updated_at": _fmt(t.updated_at),
    }


# ── 任务 CRUD ─────────────────────────────────────────────────────

@router.get("")
def list_tasks(
    date_str: Optional[str] = Query(None, alias="date"),
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """按日期获取任务列表"""
    query = db.query(DailyTask).filter(DailyTask.user_id == current_user.id)

    if date_str:
        try:
            target_date = parse_task_date(date_str)
            query = query.filter(DailyTask.date == target_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD")
    else:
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

    if status:
        query = query.filter(DailyTask.status == status)

    # 加载关联关系
    query = query.options(
        joinedload(DailyTask.subject),
        joinedload(DailyTask.course),
        joinedload(DailyTask.chapter),
    )

    tasks = query.order_by(DailyTask.date, DailyTask.sort_order, DailyTask.created_at).all()
    return {"code": 200, "data": [_task_to_dict(t) for t in tasks]}


@router.get("/range")
def get_tasks_range(
    from_date: str = Query(..., alias="from"),
    to_date: str = Query(..., alias="to"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取日期范围内的任务"""
    try:
        fd = parse_task_date(from_date)
        td = parse_task_date(to_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误")

    tasks = (
        db.query(DailyTask)
        .filter(
            DailyTask.user_id == current_user.id,
            DailyTask.date >= fd,
            DailyTask.date <= td,
        )
        .options(
            joinedload(DailyTask.subject),
            joinedload(DailyTask.course),
            joinedload(DailyTask.chapter),
        )
        .order_by(DailyTask.date, DailyTask.sort_order)
        .all()
    )
    return {"code": 200, "data": [_task_to_dict(t) for t in tasks]}


@router.post("")
def create_task(
    data: DailyTaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建任务"""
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

    # 计算 sort_order
    max_order = (
        db.query(func.max(DailyTask.sort_order))
        .filter(DailyTask.user_id == current_user.id, DailyTask.date == task_date)
        .scalar()
    ) or 0

    task = DailyTask(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        date=task_date,
        task_type=data.task_type or "video_task",
        content=data.content,
        priority=data.priority or "中",
        subject_id=subject_id,
        course_id=course_id,
        chapter_id=chapter_id,
        estimated_minutes=estimated_minutes,
        planned_start_at=planned_start,
        planned_end_at=planned_end,
        parent_id=data.parent_id,
        sort_order=data.sort_order if data.sort_order else (max_order + 1),
        notes=data.notes,
        study_record=data.study_record,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    return {"code": 200, "message": "任务创建成功", "data": _task_to_dict(task)}


@router.put("/reorder")
def reorder_tasks(
    data: DailyTaskReorder,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """批量排序"""
    for item in data.items:
        task_id = item.get("id")
        sort_order = item.get("sort_order", 0)
        if task_id:
            db.query(DailyTask).filter(
                DailyTask.id == task_id,
                DailyTask.user_id == current_user.id,
            ).update({"sort_order": sort_order})
    db.commit()
    return {"code": 200, "message": "排序已更新"}


@router.put("/{task_id}")
def update_task(
    task_id: str,
    data: DailyTaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新任务"""
    task = db.query(DailyTask).filter(
        DailyTask.id == task_id,
        DailyTask.user_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    fields_set = data.model_fields_set
    task_type = (data.task_type if "task_type" in fields_set else task.task_type) or "video_task"
    subject_id = data.subject_id if "subject_id" in fields_set else task.subject_id
    course_id = data.course_id if "course_id" in fields_set else task.course_id
    chapter_id = data.chapter_id if "chapter_id" in fields_set else task.chapter_id
    subject_id, course_id, chapter_id = resolve_task_binding(
        db,
        task_type,
        subject_id,
        course_id,
        chapter_id,
    )

    if data.content is not None:
        task.content = data.content
    task.task_type = task_type
    if data.priority is not None:
        task.priority = data.priority
    task.subject_id = subject_id
    task.course_id = course_id
    task.chapter_id = chapter_id
    estimated_minutes = data.estimated_minutes if data.estimated_minutes is not None else task.estimated_minutes
    planned_start = (
        parse_task_datetime(data.planned_start_at, "计划开始时间")
        if "planned_start_at" in fields_set else task.planned_start_at
    )
    planned_end = (
        parse_task_datetime(data.planned_end_at, "预计完成时间")
        if "planned_end_at" in fields_set else task.planned_end_at
    )
    planned_start, planned_end, estimated_minutes = resolve_task_schedule(
        planned_start, planned_end, estimated_minutes or 0
    )
    task.estimated_minutes = estimated_minutes
    task.planned_start_at = planned_start
    task.planned_end_at = planned_end
    if data.status is not None:
        apply_task_status(
            task,
            data.status,
            completion_quality=data.completion_quality,
            actual_minutes=data.actual_minutes,
        )
    elif data.actual_minutes is not None:
        task.actual_minutes = data.actual_minutes
    if data.completion_quality is not None and data.status is None:
        task.completion_quality = data.completion_quality
    if data.sort_order is not None:
        task.sort_order = data.sort_order
    if "notes" in fields_set:
        task.notes = data.notes
    if "study_record" in fields_set:
        task.study_record = data.study_record

    db.commit()
    db.refresh(task)
    return {"code": 200, "message": "任务已更新", "data": _task_to_dict(task)}


@router.patch("/{task_id}/status")
def update_task_status(
    task_id: str,
    data: DailyTaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新任务状态"""
    task = db.query(DailyTask).filter(
        DailyTask.id == task_id,
        DailyTask.user_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    apply_task_status(
        task,
        data.status,
        completion_quality=data.completion_quality,
        actual_minutes=data.actual_minutes,
    )

    db.commit()
    db.refresh(task)
    return {"code": 200, "message": "状态已更新", "data": _task_to_dict(task)}


@router.delete("/{task_id}")
def delete_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除任务（同时删除子任务）"""
    task = db.query(DailyTask).filter(
        DailyTask.id == task_id,
        DailyTask.user_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 删除子任务
    db.query(DailyTask).filter(DailyTask.parent_id == task_id).delete()
    db.delete(task)
    db.commit()
    return {"code": 200, "message": "任务已删除"}


# ── 打卡统计 ──────────────────────────────────────────────────────

@router.get("/checkin")
def get_checkin(
    date_str: str = Query(..., alias="date"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取某日打卡统计"""
    try:
        target_date = parse_task_date(date_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误")

    total, completed, total_est, total_act = db.query(
        func.count(DailyTask.id),
        func.sum(case((DailyTask.status == "已完成", 1), else_=0)),
        func.coalesce(func.sum(DailyTask.estimated_minutes), 0),
        func.coalesce(func.sum(DailyTask.actual_minutes), 0),
    ).filter(
        DailyTask.user_id == current_user.id,
        DailyTask.date == target_date,
    ).one()

    total = int(total or 0)
    completed = int(completed or 0)
    total_est = int(total_est or 0)
    total_act = int(total_act or 0)
    rate = round((completed / total * 100), 1) if total > 0 else 0

    return {
        "code": 200,
        "data": {
            "date": date_str,
            "total_tasks": total,
            "completed_tasks": completed,
            "completion_rate": rate,
            "total_estimated_minutes": total_est,
            "total_actual_minutes": total_act,
        }
    }


# ── 课程/视频选择 ────────────────────────────────────────────────

@router.get("/analytics")
def get_task_analytics(
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Aggregate task, activity and course progress metrics."""
    from app.services.daily_task_service import local_today

    end = parse_task_date(to_date) if to_date else local_today()
    start = parse_task_date(from_date) if from_date else end - timedelta(days=13)
    if start > end:
        raise HTTPException(status_code=400, detail="开始日期不能晚于结束日期")
    if (end - start).days > 366:
        raise HTTPException(status_code=400, detail="统计范围不能超过 367 天")
    return {"code": 200, "data": build_learning_analytics(db, current_user.id, start, end)}


# ── 课程/视频选择 ────────────────────────────────────────────────

@router.get("/courses")
def get_task_courses(
    subject_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取可选课程（含章节树），可按学科过滤"""
    query = db.query(Course).filter(Course.is_deleted == False)
    if subject_id:
        query = query.filter(Course.subject_id == subject_id)
    courses = query.order_by(Course.sort_order, Course.name).all()

    course_ids = [course.id for course in courses]
    chapters_by_course = {course_id: [] for course_id in course_ids}
    if course_ids:
        chapters = (
            db.query(CourseChapter)
            .filter(CourseChapter.course_id.in_(course_ids))
            .order_by(CourseChapter.course_id, CourseChapter.sort_order)
            .all()
        )
        for chapter in chapters:
            chapters_by_course[chapter.course_id].append(chapter)

    result = []
    for c in courses:
        subject_name = c.subject.name if c.subject else None
        result.append({
            "id": c.id,
            "name": c.name,
            "subject_id": c.subject_id,
            "subject_name": subject_name,
            "chapters": [
                {
                    "id": ch.id,
                    "name": ch.name,
                    "duration": ch.duration or 0,
                }
                for ch in chapters_by_course[c.id]
            ],
        })

    return {"code": 200, "data": result}


# ── 书本列表（级联选择器用） ────────────────────────────────────

@router.get("/textbooks")
def get_task_textbooks(
    subject_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取参考教材列表（可按学科过滤），用于任务创建时的级联选择"""
    query = db.query(Textbook).filter(
        Textbook.user_id == current_user.id,
    )
    if subject_id:
        query = query.filter(Textbook.subject_id == subject_id)
    items = query.order_by(Textbook.sort_order, Textbook.book_name).all()
    return {
        "code": 200,
        "data": [
            {
                "id": t.id,
                "book_name": t.book_name,
                "subject_id": t.subject_id,
                "subject_name": t.subject.name if t.subject else None,
                "teacher": t.teacher,
            }
            for t in items
        ],
    }


# ── 未完成视频列表 ────────────────────────────────────────────────

@router.get("/unfinished-videos")
def get_unfinished_videos(
    course_id: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取指定课程的章节（视频），未完成的排前面"""
    chapters = (
        db.query(CourseChapter)
        .filter(CourseChapter.course_id == course_id)
        .order_by(CourseChapter.sort_order)
        .all()
    )

    chapter_ids = [chapter.id for chapter in chapters]
    progress_by_chapter = {}
    if chapter_ids:
        progress_rows = db.query(CourseProgress).filter(
            CourseProgress.user_id == current_user.id,
            CourseProgress.chapter_id.in_(chapter_ids),
        ).all()
        progress_by_chapter = {
            progress.chapter_id: progress
            for progress in progress_rows
        }

    result = []
    for ch in chapters:
        prog = progress_by_chapter.get(ch.id)
        result.append({
            "id": ch.id,
            "name": ch.name,
            "duration": ch.duration or 0,
            "is_completed": prog.is_completed if prog else False,
            "progress_percent": round(prog.progress_percent, 1) if prog else 0,
        })

    # 未完成的排前面
    result.sort(key=lambda x: (x["is_completed"], x["name"]))

    return {"code": 200, "data": result}


# ── CLI 工具下载 ────────────────────────────────────────────────

from fastapi.responses import FileResponse
import os

CLI_FILE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "ischool_cli.py")


@router.get("/cli/download")
def download_cli():
    """下载 ischool CLI 工具"""
    if not os.path.exists(CLI_FILE_PATH):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="CLI 文件不存在")
    return FileResponse(
        CLI_FILE_PATH,
        media_type="text/plain; charset=utf-8",
        filename="ischool_cli.py",
        headers={"Content-Disposition": "attachment; filename=ischool_cli.py"}
    )


MCP_FILE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "ischool_mcp.json")


@router.get("/cli/mcp-config")
def download_mcp_config():
    """下载 ischool MCP 配置模板"""
    if not os.path.exists(MCP_FILE_PATH):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="MCP 配置文件不存在")
    return FileResponse(
        MCP_FILE_PATH,
        media_type="application/json; charset=utf-8",
        filename="ischool_mcp.json",
    )


# ── API Key 管理 ─────────────────────────────────────────────────

@router.get("/api-keys")
def list_api_keys(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取 API Key 列表"""
    keys = db.query(ApiKey).filter(
        ApiKey.user_id == current_user.id,
    ).order_by(ApiKey.created_at.desc()).all()

    return {
        "code": 200,
        "data": [
            ApiKeyResponse(
                id=k.id,
                name=k.name,
                prefix=k.prefix,
                last_used_at=k.last_used_at.isoformat() if k.last_used_at else None,
                is_active=k.is_active,
                created_at=k.created_at.isoformat() if k.created_at else None,
            ).model_dump()
            for k in keys
        ],
    }


@router.post("/api-keys")
def create_api_key(
    data: ApiKeyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建 API Key（返回明文仅一次）"""
    if not data.name.strip():
        raise HTTPException(status_code=400, detail="密钥名称不能为空")

    # 生成 ischool_ + 48 位随机 hex
    raw_key = "ischool_" + secrets.token_hex(24)
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    prefix = raw_key[:12]  # e.g. "ischool_a1b2"

    api_key = ApiKey(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        name=data.name.strip(),
        key_hash=key_hash,
        prefix=prefix,
    )
    db.add(api_key)
    db.commit()
    db.refresh(api_key)

    return {
        "code": 200,
        "data": {
            "id": api_key.id,
            "name": api_key.name,
            "plain_key": raw_key,
            "prefix": api_key.prefix,
            "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
        },
        "message": "请立即保存您的 API Key，创建后将不再显示",
    }


@router.delete("/api-keys/{key_id}")
def delete_api_key(
    key_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除 API Key"""
    key = db.query(ApiKey).filter(
        ApiKey.id == key_id,
        ApiKey.user_id == current_user.id,
    ).first()
    if not key:
        raise HTTPException(status_code=404, detail="API Key 不存在")

    db.delete(key)
    db.commit()
    return {"code": 200, "message": "API Key 已删除"}
