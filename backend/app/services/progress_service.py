"""进度服务"""
import uuid
from datetime import datetime, timezone, date
from typing import Optional
from sqlalchemy.orm import Session
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.models.progress import CourseProgress
from app.models.daily_activity import DailyActivity
from app.schemas.progress import ProgressResponse
from app.services.daily_task_service import complete_tasks_for_binding


def _log_daily_activity(db: Session, user_id: str, seconds_watched: float):
    """记录当日学习分钟数"""
    if seconds_watched <= 0:
        return
    today = datetime.now(timezone.utc).date()
    minutes = round(seconds_watched / 60)
    if minutes <= 0:
        return

    activity = db.query(DailyActivity).filter(
        DailyActivity.user_id == user_id,
        DailyActivity.date == today,
    ).first()

    if activity:
        activity.minutes_watched += minutes
        activity.courses_played += 1
    else:
        activity = DailyActivity(
            id=str(uuid.uuid4()),
            user_id=user_id,
            date=today,
            minutes_watched=minutes,
            courses_played=1,
        )
        db.add(activity)


def _get_duration(db: Session, course_id: str, chapter_id: Optional[str] = None) -> float:
    """获取课程或章节的时长"""
    if chapter_id:
        chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
        if chapter and chapter.duration:
            return chapter.duration
    # Fallback: 所有章节时长总和
    total = db.query(db.func.sum(CourseChapter.duration)).filter(
        CourseChapter.course_id == course_id
    ).scalar()
    if total:
        return float(total)
    # 最后的 fallback
    course = db.query(Course).filter(Course.id == course_id).first()
    return course.duration if course and course.duration else 0


def _validate_chapter_course(db: Session, course_id: str, chapter_id: Optional[str]) -> None:
    if not chapter_id:
        return
    chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
    if not chapter:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="视频不存在")
    if chapter.course_id != course_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="视频不属于当前课程")


def get_progress(db: Session, course_id: str, user_id: str = None, chapter_id: Optional[str] = None) -> Optional[CourseProgress]:
    """获取课程/章节播放进度"""
    q = db.query(CourseProgress).filter(CourseProgress.course_id == course_id)
    if user_id:
        q = q.filter(CourseProgress.user_id == user_id)
    if chapter_id:
        q = q.filter(CourseProgress.chapter_id == chapter_id)
    return q.first()


def update_progress(
    db: Session,
    course_id: str,
    position: float,
    user_id: str = None,
    chapter_id: Optional[str] = None,
    is_completed: bool = False,
    played_seconds: Optional[float] = None,
) -> ProgressResponse:
    """更新播放进度

    学习时长统计策略：
    - 前端提供 played_seconds 时：直接使用实际播放秒数（壁钟时间，不受 seek/倍速影响）
    - played_seconds = 0：不记录（标记完成等元数据操作）
    - 未提供 played_seconds（旧客户端）：用 position delta 估算，限制单次最多 600 秒
    """
    if not user_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="需要 user_id")

    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="课程不存在")
    _validate_chapter_course(db, course_id, chapter_id)

    # 查询或创建进度记录（区分 chapter_id）
    filters = [
        CourseProgress.course_id == course_id,
        CourseProgress.user_id == user_id,
    ]
    if chapter_id:
        filters.append(CourseProgress.chapter_id == chapter_id)
    else:
        filters.append(CourseProgress.chapter_id.is_(None))

    progress = db.query(CourseProgress).filter(*filters).first()
    duration = _get_duration(db, course_id, chapter_id)

    if progress:
        old_position = progress.last_position
        progress.last_position = position
        progress.last_played_at = datetime.now(timezone.utc)
        if duration > 0:
            progress.progress_percent = min(round((position / duration) * 100, 1), 100.0)
        if chapter_id:
            progress.chapter_id = chapter_id
        if is_completed:
            progress.is_completed = True
            # 标记完成时重置进度条和播放位置，防止重复点击自动播放
            progress.progress_percent = 0.0
            progress.last_position = 0.0
            progress.completed_at = datetime.now(timezone.utc)

            complete_tasks_for_binding(db, user_id, course_id, chapter_id, progress.completed_at)

        # 学习时长统计已迁移到心跳机制 (POST /learning/heartbeat)
    else:
        progress_percent = 0
        if duration > 0:
            progress_percent = min(round((position / duration) * 100, 1), 100.0)
        progress = CourseProgress(
            id=str(uuid.uuid4()),
            course_id=course_id,
            chapter_id=chapter_id,
            user_id=user_id,
            last_position=position,
            progress_percent=progress_percent,
            last_played_at=datetime.now(timezone.utc)
        )
        if is_completed:
            progress.is_completed = True
            progress.progress_percent = 0.0
            progress.last_position = 0.0
            progress.completed_at = datetime.now(timezone.utc)
            complete_tasks_for_binding(db, user_id, course_id, chapter_id, progress.completed_at)
        db.add(progress)

        # 学习时长统计已迁移到心跳机制 (POST /learning/heartbeat)
        # 不再从进度更新中记录时间

    db.commit()
    db.refresh(progress)

    return ProgressResponse(
        id=progress.id,
        course_id=progress.course_id,
        chapter_id=progress.chapter_id,
        is_completed=progress.is_completed,
        progress_percent=progress.progress_percent,
        last_position=progress.last_position,
        last_played_at=progress.last_played_at,
        completed_at=progress.completed_at
    )


def mark_completed(
    db: Session,
    course_id: str,
    user_id: str = None,
    chapter_id: Optional[str] = None
) -> ProgressResponse:
    """标记课程/章节为已完成"""
    if not user_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="需要 user_id")

    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="课程不存在")
    _validate_chapter_course(db, course_id, chapter_id)

    filters = [
        CourseProgress.course_id == course_id,
        CourseProgress.user_id == user_id,
    ]
    if chapter_id:
        filters.append(CourseProgress.chapter_id == chapter_id)
    else:
        filters.append(CourseProgress.chapter_id.is_(None))

    progress = db.query(CourseProgress).filter(*filters).first()
    duration = _get_duration(db, course_id, chapter_id)
    now = datetime.now(timezone.utc)

    if progress:
        # 标记完成时不补记剩余时长，用户可能根本没看完
        progress.is_completed = True
        # 重置进度条和播放位置
        progress.progress_percent = 0.0
        progress.last_position = 0.0
        progress.completed_at = now
        progress.last_played_at = now
    else:
        progress = CourseProgress(
            id=str(uuid.uuid4()),
            course_id=course_id,
            chapter_id=chapter_id,
            user_id=user_id,
            is_completed=True,
            progress_percent=0.0,
            last_position=0.0,
            last_played_at=now,
            completed_at=now
        )
        db.add(progress)
        # 新进度标记完成也不记录时长，用户没有实际观看

    complete_tasks_for_binding(db, user_id, course_id, chapter_id, now)

    db.commit()
    db.refresh(progress)

    return ProgressResponse(
        id=progress.id,
        course_id=progress.course_id,
        chapter_id=progress.chapter_id,
        is_completed=progress.is_completed,
        progress_percent=progress.progress_percent,
        last_position=progress.last_position,
        last_played_at=progress.last_played_at,
        completed_at=progress.completed_at
    )


def delete_progress(db: Session, course_id: str, user_id: str = None, chapter_id: Optional[str] = None) -> bool:
    """删除课程/章节播放进度"""
    filters = [CourseProgress.course_id == course_id]
    if user_id:
        filters.append(CourseProgress.user_id == user_id)
    if chapter_id:
        filters.append(CourseProgress.chapter_id == chapter_id)
    progress = db.query(CourseProgress).filter(*filters).first()
    if progress:
        db.delete(progress)
        db.commit()
        return True
    return False
