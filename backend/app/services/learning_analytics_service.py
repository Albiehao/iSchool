"""Aggregate trustworthy learning metrics from activity, task and progress data."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from math import ceil

from sqlalchemy.orm import Session

from app.models.course_chapter import CourseChapter
from app.models.daily_activity import DailyActivity, DailySubjectActivity
from app.models.daily_task import DailyTask
from app.models.enrollment import CourseEnrollment
from app.models.progress import CourseProgress
from app.models.subject import Subject
from app.services.daily_task_service import normalize_datetime


def _effective_minutes(activity: DailyActivity | None) -> int:
    if not activity:
        return 0
    watched = int(activity.minutes_watched or 0)
    focused = ceil((activity.focus_seconds or 0) / 60)
    # Video heartbeat and focus timer can overlap, so do not add them together.
    return max(watched, focused)


def build_learning_analytics(
    db: Session,
    user_id: str,
    from_date: date,
    to_date: date,
) -> dict:
    activities = db.query(DailyActivity).filter(
        DailyActivity.user_id == user_id,
        DailyActivity.date >= from_date,
        DailyActivity.date <= to_date,
    ).all()
    activity_by_date = {item.date: item for item in activities}

    tasks = db.query(DailyTask).filter(
        DailyTask.user_id == user_id,
        DailyTask.date >= from_date,
        DailyTask.date <= to_date,
    ).all()
    tasks_by_date: dict[date, list[DailyTask]] = defaultdict(list)
    for task in tasks:
        tasks_by_date[task.date].append(task)

    daily = []
    cursor = from_date
    while cursor <= to_date:
        day_tasks = tasks_by_date.get(cursor, [])
        completed = [task for task in day_tasks if task.status == "已完成"]
        activity = activity_by_date.get(cursor)
        daily.append({
            "date": cursor.isoformat(),
            "study_minutes": _effective_minutes(activity),
            "watched_minutes": int(activity.minutes_watched or 0) if activity else 0,
            "focus_minutes": ceil((activity.focus_seconds or 0) / 60) if activity else 0,
            "tasks_total": len(day_tasks),
            "tasks_completed": len(completed),
            "completion_rate": round(len(completed) / len(day_tasks) * 100, 1) if day_tasks else 0,
        })
        cursor += timedelta(days=1)

    completed_tasks = [task for task in tasks if task.status == "已完成"]
    timed_tasks = [
        task for task in completed_tasks
        if task.planned_end_at and (task.actual_end_at or task.completed_at)
    ]
    on_time = sum(
        1 for task in timed_tasks
        if normalize_datetime(task.actual_end_at or task.completed_at)
        <= normalize_datetime(task.planned_end_at)
    )
    estimated_tasks = [
        task for task in completed_tasks
        if (task.estimated_minutes or 0) > 0 and (task.actual_minutes or 0) > 0
    ]
    accuracy_values = [
        max(0, 100 - abs(task.actual_minutes - task.estimated_minutes) / task.estimated_minutes * 100)
        for task in estimated_tasks
    ]

    active_dates = {
        item["date"] for item in daily
        if item["study_minutes"] > 0 or item["tasks_completed"] > 0
    }
    streak = 0
    cursor = to_date
    while cursor.isoformat() in active_dates:
        streak += 1
        cursor -= timedelta(days=1)

    subject_rows = (
        db.query(DailySubjectActivity, Subject)
        .join(Subject, DailySubjectActivity.subject_id == Subject.id)
        .filter(
            DailySubjectActivity.user_id == user_id,
            DailySubjectActivity.date >= from_date,
            DailySubjectActivity.date <= to_date,
        )
        .all()
    )
    subject_totals: dict[tuple[str, str], int] = defaultdict(int)
    for item, subject in subject_rows:
        subject_totals[(subject.id, subject.name)] += int(item.minutes_watched or 0)
    subject_total_minutes = sum(subject_totals.values())
    subjects = [
        {
            "subject_id": subject_id,
            "subject_name": subject_name,
            "minutes": minutes,
            "percentage": round(minutes / subject_total_minutes * 100, 1) if subject_total_minutes else 0,
        }
        for (subject_id, subject_name), minutes in sorted(
            subject_totals.items(), key=lambda pair: pair[1], reverse=True
        )
    ]

    enrolled_course_ids = [row[0] for row in db.query(CourseEnrollment.course_id).filter(
        CourseEnrollment.user_id == user_id
    ).all()]
    total_chapters = 0
    completed_chapters = 0
    if enrolled_course_ids:
        total_chapters = db.query(CourseChapter).filter(
            CourseChapter.course_id.in_(enrolled_course_ids)
        ).count()
        completed_chapters = db.query(CourseProgress).filter(
            CourseProgress.user_id == user_id,
            CourseProgress.course_id.in_(enrolled_course_ids),
            CourseProgress.chapter_id.isnot(None),
            CourseProgress.is_completed.is_(True),
        ).count()

    quality_counts = Counter(
        task.completion_quality for task in completed_tasks if task.completion_quality
    )
    total_study_minutes = sum(item["study_minutes"] for item in daily)
    return {
        "range": {"from": from_date.isoformat(), "to": to_date.isoformat()},
        "summary": {
            "study_minutes": total_study_minutes,
            "active_days": len(active_dates),
            "streak_days": streak,
            "tasks_total": len(tasks),
            "tasks_completed": len(completed_tasks),
            "completion_rate": round(len(completed_tasks) / len(tasks) * 100, 1) if tasks else 0,
            "planned_minutes": sum(task.estimated_minutes or 0 for task in tasks),
            "reported_task_minutes": sum(task.actual_minutes or 0 for task in completed_tasks),
            "on_time_rate": round(on_time / len(timed_tasks) * 100, 1) if timed_tasks else None,
            "estimate_accuracy": round(sum(accuracy_values) / len(accuracy_values), 1) if accuracy_values else None,
            "completed_chapters": completed_chapters,
            "total_chapters": total_chapters,
        },
        "daily": daily,
        "subjects": subjects,
        "quality": {
            "仓促": quality_counts.get("仓促", 0),
            "正好": quality_counts.get("正好", 0),
            "轻松": quality_counts.get("轻松", 0),
        },
    }
