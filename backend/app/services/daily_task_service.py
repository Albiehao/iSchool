"""Daily task validation, binding, scheduling and status helpers."""
from datetime import date, datetime, timedelta
from math import ceil
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.models.daily_task import DailyTask
from app.models.subject import Subject


LOCAL_TZ = ZoneInfo("Asia/Shanghai")
TASK_TYPES = {"video_task", "generic"}
TASK_STATUSES = {"未开始", "进行中", "已完成"}


def local_today() -> date:
    return datetime.now(LOCAL_TZ).date()


def local_now() -> datetime:
    """Return local wall-clock time for timezone-less database columns."""
    return datetime.now(LOCAL_TZ).replace(tzinfo=None)


def normalize_datetime(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(LOCAL_TZ).replace(tzinfo=None)
    return value


def parse_task_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD") from exc


def parse_task_datetime(value: Optional[str], field_name: str) -> Optional[datetime]:
    if value is None or value == "":
        return None
    try:
        return normalize_datetime(datetime.fromisoformat(value))
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"{field_name}格式错误") from exc


def resolve_task_schedule(
    planned_start_at: Optional[datetime],
    planned_end_at: Optional[datetime],
    estimated_minutes: int,
) -> Tuple[Optional[datetime], Optional[datetime], int]:
    start = normalize_datetime(planned_start_at)
    end = normalize_datetime(planned_end_at)
    minutes = max(0, int(estimated_minutes or 0))
    if minutes > 1440:
        raise HTTPException(status_code=400, detail="预计时长不能超过 1440 分钟")
    if start and not end and minutes:
        end = start + timedelta(minutes=minutes)
    if start and end:
        if end <= start:
            raise HTTPException(status_code=400, detail="预计完成时间必须晚于开始时间")
        if not minutes:
            minutes = max(1, ceil((end - start).total_seconds() / 60))
    return start, end, minutes


def resolve_task_binding(
    db: Session,
    task_type: str,
    subject_id: Optional[str],
    course_id: Optional[str],
    chapter_id: Optional[str],
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Validate a task binding and fill parent IDs from the selected video."""
    if task_type not in TASK_TYPES:
        raise HTTPException(status_code=400, detail="任务类型无效")
    if task_type == "generic":
        if subject_id and not db.query(Subject).filter(Subject.id == subject_id).first():
            raise HTTPException(status_code=404, detail="科目不存在")
        return subject_id, None, None

    if not course_id and not chapter_id:
        raise HTTPException(status_code=400, detail="课程任务至少需要绑定一门课程")

    chapter = None
    if chapter_id:
        chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
        if not chapter:
            raise HTTPException(status_code=404, detail="视频不存在")
        if course_id and chapter.course_id != course_id:
            raise HTTPException(status_code=400, detail="所选视频不属于所选课程")
        course_id = chapter.course_id

    course = None
    if course_id:
        course = db.query(Course).filter(
            Course.id == course_id,
            Course.is_deleted == False,
        ).first()
        if not course:
            raise HTTPException(status_code=404, detail="课程不存在或已删除")
        if subject_id and course.subject_id and subject_id != course.subject_id:
            raise HTTPException(status_code=400, detail="所选课程不属于所选科目")
        if course.subject_id:
            subject_id = course.subject_id

    if subject_id and not db.query(Subject).filter(Subject.id == subject_id).first():
        raise HTTPException(status_code=404, detail="科目不存在")

    return subject_id, course_id, chapter_id


def apply_task_status(
    task: DailyTask,
    status: str,
    completion_quality: Optional[str] = None,
    actual_minutes: Optional[int] = None,
    now: Optional[datetime] = None,
) -> None:
    if status not in TASK_STATUSES:
        raise HTTPException(status_code=400, detail="任务状态无效")
    current = normalize_datetime(now) or local_now()
    task.status = status

    if status == "未开始":
        task.actual_start_at = None
        task.actual_end_at = None
        task.completed_at = None
        task.completion_quality = None
    elif status == "进行中":
        task.actual_start_at = task.actual_start_at or current
        task.actual_end_at = None
        task.completed_at = None
        task.completion_quality = None
    else:
        task.actual_start_at = task.actual_start_at or current
        task.actual_end_at = current
        task.completed_at = current
        if completion_quality is not None:
            task.completion_quality = completion_quality
        if actual_minutes is None and not task.actual_minutes and task.actual_start_at:
            elapsed = (current - normalize_datetime(task.actual_start_at)).total_seconds()
            task.actual_minutes = max(1, ceil(max(0, elapsed) / 60))

    if actual_minutes is not None:
        if actual_minutes < 0 or actual_minutes > 1440:
            raise HTTPException(status_code=400, detail="实际时长应在 0 到 1440 分钟之间")
        task.actual_minutes = actual_minutes


def complete_tasks_for_binding(
    db: Session,
    user_id: str,
    course_id: Optional[str],
    chapter_id: Optional[str],
    completed_at: Optional[datetime] = None,
) -> int:
    """Complete pending tasks bound to a completed course or video."""
    if not course_id and not chapter_id:
        return 0

    query = db.query(DailyTask).filter(
        DailyTask.user_id == user_id,
        DailyTask.task_type == "video_task",
        DailyTask.status != "已完成",
    )
    if chapter_id:
        query = query.filter(DailyTask.chapter_id == chapter_id)
    else:
        query = query.filter(
            DailyTask.course_id == course_id,
            DailyTask.chapter_id.is_(None),
        )
    tasks = query.all()
    now = normalize_datetime(completed_at) or local_now()
    for task in tasks:
        apply_task_status(task, "已完成", now=now)
    return len(tasks)
