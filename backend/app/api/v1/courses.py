"""课程 API 路由"""
import base64
from typing import Optional
import os
import threading
import httpx
from app.services.media_proxy import get_media_proxy_client
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Query, BackgroundTasks
from pydantic import BaseModel
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from starlette.background import BackgroundTask
from sqlalchemy.orm import Session
from app.core.database import get_db, DATA_DIR
from app.schemas.course import (
    CourseCreate, CourseUpdate, CourseResponse, CourseListResponse,
    ScanResult, ScanRequest, CoursePlayerData,
    ChapterWithProgress, ChapterProgressBrief,
    FolderWithChapters, ChapterBrief
)
from app.schemas.course_chapter import CourseChapterResponse
from app.schemas.progress import ProgressCreate, ProgressUpdate, ProgressResponse
from app.schemas.heartbeat import HeartbeatRequest
from app.services import course_service, scanner_service, video_service, progress_service
from app.services.log_service import db_log
from app.utils.video_utils import THUMBNAIL_DIR, generate_thumbnail, get_chapter_thumbnail
from app.services.storage_service import resolve_alias_path, list_storage_sources, ALIAS_PREFIX
from app.models.plugin_binding import PluginBinding
import json
from app.core.auth import require_admin, get_current_user
from app.plugins.builtin.iqihang_plugin import _CC_SITEID as IQIHANG_CC_SITEID
from app.models.user import User
from app.models.course import Course
from app.models.scan_task import ScanTask
from app.models.course_chapter import CourseChapter
from app.models.course_group import CourseGroup
from app.models.course_folder import CourseFolder
from app.models.progress import CourseProgress
from app.models.enrollment import CourseEnrollment
from app.models.group_enrollment import GroupEnrollment

COURSE_COVERS_DIR = os.path.join(DATA_DIR, "course_covers")

router = APIRouter()


def _trigger_background_thumbnails(course_id: str):
    """启动后台线程为插件源章节生成缩略图（懒加载触发）"""
    from app.api.v1.course_chapters import _background_plugin_thumbnails
    t = threading.Thread(
        target=_background_plugin_thumbnails,
        args=(course_id,),
        daemon=True,
    )
    t.start()


@router.get("/courses", response_model=dict)
def get_courses(
    page: int = 1,
    page_size: int = 12,
    folder_name: Optional[str] = None,
    search: Optional[str] = None,
    subject_id: Optional[str] = None,
    category_id: Optional[str] = None,
    course_group_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """获取课程列表"""
    result = course_service.get_courses(
        db, page=page, page_size=page_size,
        folder_name=folder_name, search=search,
        subject_id=subject_id, category_id=category_id,
        course_group_id=course_group_id
    )
    return {
        "code": 200,
        "message": "success",
        "data": result.model_dump()
    }


@router.get("/courses/progress", response_model=dict)
def get_user_progress_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户的学习统计摘要"""
    from app.models.progress import CourseProgress
    from sqlalchemy import func

    all_progress = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id
    ).order_by(CourseProgress.last_played_at.desc().nullslast()).limit(20).all()

    completed_count = db.query(func.count(CourseProgress.id)).filter(
        CourseProgress.user_id == current_user.id,
        CourseProgress.is_completed == True,
    ).scalar() or 0

    total_count = db.query(func.count(CourseProgress.id)).filter(
        CourseProgress.user_id == current_user.id
    ).scalar() or 0

    in_progress_count = total_count - completed_count

    recent_courses = []
    for p in all_progress:
        course = db.query(Course).filter(Course.id == p.course_id).first()
        course_name = course.name if course else None
        group_name = None
        if course and course.course_group_id:
            group = db.query(CourseGroup).filter(CourseGroup.id == course.course_group_id).first()
            if group:
                group_name = group.name
        # 获取最近播放的章节名
        chapter_name = None
        chapter_thumb_url = None
        if p.chapter_id:
            chapter = db.query(CourseChapter).filter(CourseChapter.id == p.chapter_id).first()
            if chapter:
                chapter_name = chapter.name
                # 尝试获取视频缩略图
                thumb_filename = f"{chapter.id}.jpg"
                thumb_path = os.path.join(THUMBNAIL_DIR, thumb_filename)
                if os.path.exists(thumb_path):
                    chapter_thumb_url = f"/api/v1/thumbnails/{thumb_filename}"
                elif chapter.file_path and chapter.file_path.startswith("plugin:"):
                    # 插件源：检查缓存缩略图
                    chapter_thumb_url = get_chapter_thumbnail(chapter.id)
                else:
                    # 本地文件：尝试懒生成
                    try:
                        thumb = generate_thumbnail(chapter.file_path, chapter.id, seek_seconds=5)
                        if thumb:
                            chapter_thumb_url = thumb
                    except Exception:
                        pass
        recent_courses.append({
            "id": p.id,
            "course_id": p.course_id,
            "course_name": course_name,
            "group_name": group_name,
            "chapter_name": chapter_name,
            "chapter_id": p.chapter_id,
            "cover_image": course.cover_image if course else None,
            "chapter_thumb_url": chapter_thumb_url,
            "progress_percent": p.progress_percent,
            "is_completed": p.is_completed,
            "last_played_at": p.last_played_at.isoformat() if p.last_played_at else None,
        })

    completion_rate = round((completed_count / total_count * 100) if total_count > 0 else 0, 1)

    return {
        "code": 200,
        "data": {
            "completed_count": completed_count,
            "in_progress_count": in_progress_count,
            "total_count": total_count,
            "completion_rate": completion_rate,
            "recent_courses": recent_courses,
        }
    }


@router.get("/courses/recent-groups", response_model=dict)
def get_recent_course_groups(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取最近播放的课程组（按最后播放时间排序）"""
    from app.models.progress import CourseProgress

    recent_groups = []
    seen_group_ids = set()
    progresses = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id,
        CourseProgress.course_id.isnot(None),
    ).order_by(CourseProgress.last_played_at.desc().nullslast()).limit(50).all()

    for p in progresses:
        if len(recent_groups) >= 6:
            break
        course = db.query(Course).filter(Course.id == p.course_id).first()
        if not course or not course.course_group_id:
            continue
        gid = course.course_group_id
        if gid in seen_group_ids:
            continue
        seen_group_ids.add(gid)
        group = db.query(CourseGroup).filter(CourseGroup.id == gid).first()
        if not group:
            continue
        # 获取组内最近播放的章节信息
        latest_chapter_name = None
        if p.chapter_id:
            ch = db.query(CourseChapter).filter(CourseChapter.id == p.chapter_id).first()
            if ch:
                latest_chapter_name = ch.name
        recent_groups.append({
            "id": group.id,
            "name": group.name,
            "cover_image": group.cover_image,
            "course_count": group.course_count,
            "course_id": course.id,
            "chapter_name": latest_chapter_name,
            "progress_percent": p.progress_percent,
            "last_played_at": p.last_played_at.isoformat() if p.last_played_at else None,
        })

    return {"code": 200, "data": recent_groups}


@router.get("/courses/stats", response_model=dict)
def get_learning_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取个人学习统计（含热力图数据）"""
    from app.models.progress import CourseProgress
    from app.models.daily_activity import DailyActivity
    from app.models.daily_task import DailyTask
    from app.models.vocab_record import DailyVocabRecord
    from app.models.enrollment import CourseEnrollment
    from app.models.group_enrollment import GroupEnrollment
    from sqlalchemy import func
    from datetime import timedelta, datetime
    from zoneinfo import ZoneInfo

    today = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    year_ago = today - timedelta(days=365)

    # ── 总学习时长（分钟） ──
    total_minutes = db.query(func.sum(DailyActivity.minutes_watched)).filter(
        DailyActivity.user_id == current_user.id
    ).scalar() or 0

    # ── 已完成课程数 ──
    completed_count = db.query(func.count(CourseProgress.id)).filter(
        CourseProgress.user_id == current_user.id,
        CourseProgress.is_completed == True,
    ).scalar() or 0

    # ── 学习天数（有活动的天数） ──
    active_days = db.query(func.count(DailyActivity.id)).filter(
        DailyActivity.user_id == current_user.id
    ).scalar() or 0

    # ── 当前连续学习天数（streak） ──
    streak = 0
    check_date = today
    while True:
        day_activity = db.query(DailyActivity).filter(
            DailyActivity.user_id == current_user.id,
            DailyActivity.date == check_date,
            DailyActivity.minutes_watched > 0,
        ).first()
        if day_activity:
            streak += 1
            check_date -= timedelta(days=1)
        else:
            break

    # ── 热力图数据（最近365天） ──
    activities = db.query(DailyActivity).filter(
        DailyActivity.user_id == current_user.id,
        DailyActivity.date >= year_ago,
        DailyActivity.date <= today,
    ).order_by(DailyActivity.date).all()

    heatmap = {str(a.date): a.minutes_watched for a in activities}

    # ── 首页任务看板 ──
    today_tasks = db.query(func.count(DailyTask.id)).filter(
        DailyTask.user_id == current_user.id,
        DailyTask.date == today,
    ).scalar() or 0
    today_completed_tasks = db.query(func.count(DailyTask.id)).filter(
        DailyTask.user_id == current_user.id,
        DailyTask.date == today,
        DailyTask.status == "已完成",
    ).scalar() or 0
    today_task_completion_rate = round(
        today_completed_tasks / today_tasks * 100, 1
    ) if today_tasks else 0

    # ── 已选课程下的全部视频课数（直接选课 + 课程组选课去重） ──
    direct_course_ids = {
        row[0] for row in db.query(CourseEnrollment.course_id).filter(
            CourseEnrollment.user_id == current_user.id
        ).all()
    }
    enrolled_group_ids = {
        row[0] for row in db.query(GroupEnrollment.group_id).filter(
            GroupEnrollment.user_id == current_user.id
        ).all()
    }
    group_course_ids = set()
    if enrolled_group_ids:
        group_course_ids = {
            row[0] for row in db.query(Course.id).filter(
                Course.course_group_id.in_(enrolled_group_ids),
                Course.is_deleted == False,
            ).all()
        }
    selected_course_ids = direct_course_ids | group_course_ids
    selected_video_count = 0
    if selected_course_ids:
        selected_video_count = db.query(func.count(CourseChapter.id)).filter(
            CourseChapter.course_id.in_(selected_course_ids)
        ).scalar() or 0

    # ── 累计背诵单词数（新学 + 复习） ──
    vocab_total = db.query(
        func.coalesce(func.sum(DailyVocabRecord.new_words + DailyVocabRecord.review_words), 0)
    ).filter(DailyVocabRecord.user_id == current_user.id).scalar() or 0

    return {
        "code": 200,
        "data": {
            "total_minutes": int(total_minutes),
            "completed_count": completed_count,
            "active_days": active_days,
            "streak": streak,
            "heatmap": heatmap,
            "today_tasks": int(today_tasks),
            "today_completed_tasks": int(today_completed_tasks),
            "today_task_completion_rate": today_task_completion_rate,
            "selected_video_count": int(selected_video_count),
            "vocab_total": int(vocab_total),
        }
    }


@router.get("/courses/subject-stats", response_model=dict)
def get_subject_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当日学科学习时长分布（基于心跳上报的实际观看时间）"""
    from app.models.daily_activity import DailySubjectActivity
    from app.models.subject import Subject
    from sqlalchemy import func
    from datetime import datetime, timezone

    today = datetime.now(timezone.utc).date()

    rows = (
        db.query(
            Subject.name,
            func.sum(DailySubjectActivity.minutes_watched).label("minutes"),
        )
        .select_from(DailySubjectActivity)
        .join(Subject, DailySubjectActivity.subject_id == Subject.id)
        .filter(
            DailySubjectActivity.user_id == current_user.id,
            DailySubjectActivity.date == today,
        )
        .group_by(Subject.name)
        .order_by(func.sum(DailySubjectActivity.minutes_watched).desc())
        .all()
    )

    total = sum(row.minutes for row in rows) if rows else 0
    items = [
        {"name": row.name, "count": row.minutes, "percentage": round(row.minutes / total * 100, 1) if total > 0 else 0}
        for row in rows
    ]

    return {"code": 200, "data": {"items": items, "total": total}}


@router.get("/courses/daily-trend", response_model=dict)
def get_daily_trend(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取最近 14 天的学习时长趋势"""
    from app.models.daily_activity import DailyActivity
    from datetime import timedelta, datetime, timezone

    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=13)

    rows = (
        db.query(DailyActivity.date, DailyActivity.minutes_watched, DailyActivity.focus_seconds)
        .filter(
            DailyActivity.user_id == current_user.id,
            DailyActivity.date >= first_day,
            DailyActivity.date <= today,
        )
        .order_by(DailyActivity.date)
        .all()
    )

    data_map = {str(row.date): {"minutes": row.minutes_watched, "focus_minutes": round(row.focus_seconds / 60)} for row in rows}

    items = []
    for i in range(14):
        d = today - timedelta(days=13 - i)
        date_str = str(d)
        items.append({
            "date": date_str,
            "weekday": ["日","一","二","三","四","五","六"][d.weekday()],
            "label": f"{d.month}/{d.day}",
            "minutes": data_map.get(date_str, {}).get("minutes", 0),
            "focus_minutes": data_map.get(date_str, {}).get("focus_minutes", 0),
        })

    return {"code": 200, "data": items}


class FocusRequest(BaseModel):
    focus_seconds: int


@router.post("/learning/focus")
def report_focus_seconds(
    data: FocusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """上报专注时间（前端从视线检测获取的实际看屏秒数，增量上报）"""
    from app.models.daily_activity import DailyActivity
    from datetime import datetime, timezone
    import uuid

    if data.focus_seconds <= 0:
        return {"code": 200, "message": "ok"}

    today = datetime.now(timezone.utc).date()

    activity = db.query(DailyActivity).filter(
        DailyActivity.user_id == current_user.id,
        DailyActivity.date == today,
    ).first()
    if activity:
        activity.focus_seconds += data.focus_seconds
    else:
        activity = DailyActivity(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            date=today,
            minutes_watched=0,
            focus_seconds=data.focus_seconds,
            courses_played=0,
        )
        db.add(activity)

    db.commit()
    return {"code": 200, "message": "ok"}


@router.get("/learning/focus")
def get_focus_seconds(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取今日专注时间（秒）"""
    from app.models.daily_activity import DailyActivity
    from datetime import datetime, timezone

    today = datetime.now(timezone.utc).date()

    activity = db.query(DailyActivity).filter(
        DailyActivity.user_id == current_user.id,
        DailyActivity.date == today,
    ).first()
    focus_seconds = activity.focus_seconds if activity else 0

    return {
        "code": 200,
        "data": {
            "focus_seconds": focus_seconds,
        }
    }


@router.get("/learning/focus/weekly")
def get_weekly_focus(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取最近 7 天的专注时间分布（秒）"""
    from app.models.daily_activity import DailyActivity
    from datetime import timedelta, datetime, timezone

    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=6)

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

    data_map = {str(row.date): (row.focus_seconds or 0) for row in rows}

    items = []
    for i in range(7):
        d = first_day + timedelta(days=i)
        date_str = str(d)
        items.append({
            "date": date_str,
            "weekday": ["日","一","二","三","四","五","六"][d.weekday()],
            "label": f"{d.month}/{d.day}",
            "focus_seconds": data_map.get(date_str, 0),
        })

    return {"code": 200, "data": items}


@router.post("/learning/heartbeat")
def learning_heartbeat(
    data: HeartbeatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """学习心跳：前端每 60s 上报一次，表示用户正在观看视频
    每次心跳 = 1 分钟学习时长，包含当前所学学科
    """
    from app.models.daily_activity import DailyActivity, DailySubjectActivity
    from datetime import datetime, timezone
    import uuid

    today = datetime.now(timezone.utc).date()

    # 1. 更新总学习时长
    activity = db.query(DailyActivity).filter(
        DailyActivity.user_id == current_user.id,
        DailyActivity.date == today,
    ).first()
    if activity:
        activity.minutes_watched += 1
    else:
        activity = DailyActivity(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            date=today,
            minutes_watched=1,
            courses_played=0,
        )
        db.add(activity)

    # 2. 更新学科学习时长
    sub_activity = db.query(DailySubjectActivity).filter(
        DailySubjectActivity.user_id == current_user.id,
        DailySubjectActivity.subject_id == data.subject_id,
        DailySubjectActivity.date == today,
    ).first()
    if sub_activity:
        sub_activity.minutes_watched += 1
    else:
        sub_activity = DailySubjectActivity(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            subject_id=data.subject_id,
            date=today,
            minutes_watched=1,
        )
        db.add(sub_activity)

    db.commit()
    return {"code": 200, "message": "ok"}


@router.get("/courses/selectable", response_model=dict)
def get_selectable_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取可选课程（含课程组 + 独立课程），供选课页使用"""
    courses = db.query(Course).filter(Course.is_deleted == False).order_by(Course.sort_order).all()

    # 获取当前用户所有已选课程ID
    enrolled_course_ids = {
        e.course_id for e in db.query(CourseEnrollment).filter(
            CourseEnrollment.user_id == current_user.id
        ).all()
    }
    # 获取当前用户已选的 GroupEnrollment
    enrolled_group_ids = {
        ge.group_id for ge in db.query(GroupEnrollment).filter(
            GroupEnrollment.user_id == current_user.id
        ).all()
    }

    # 按课程组分组
    groups_map = {}
    standalone_courses = []
    for course in courses:
        gid = course.course_group_id
        # 所有课程都加入独立列表（分组里的也是独立课程）
        chapters = db.query(CourseChapter).filter(
            CourseChapter.course_id == course.id
        ).order_by(CourseChapter.sort_order).with_entities(
            CourseChapter.id, CourseChapter.name, CourseChapter.duration, CourseChapter.sort_order
        ).all()
        standalone_courses.append({
            "id": course.id,
            "name": course.name,
            "description": course.description,
            "cover_image": course.cover_image,
            "chapter_count": len(chapters),
            "chapters": [
                {"id": ch.id, "name": ch.name, "duration": ch.duration, "sort_order": ch.sort_order}
                for ch in chapters
            ],
            "is_enrolled": course.id in enrolled_course_ids,
            "group_id": gid,
        })

        if gid:
            if gid not in groups_map:
                groups_map[gid] = {"course_list": [], "group": None}
            groups_map[gid]["course_list"].append({
                "id": course.id,
                "name": course.name,
                "description": course.description,
                "cover_image": course.cover_image,
                "chapter_count": len(chapters),
                "chapters": [
                    {"id": ch.id, "name": ch.name, "duration": ch.duration, "sort_order": ch.sort_order}
                    for ch in chapters
                ],
            })
            if groups_map[gid]["group"] is None:
                groups_map[gid]["group"] = db.query(CourseGroup).filter(CourseGroup.id == gid).first()

    # 组装课程组信息
    group_list = []
    for gid, data in groups_map.items():
        course_list = data["course_list"]
        is_enrolled = gid in enrolled_group_ids
        group = data["group"]
        cover_image = group.cover_image if group else None
        if not cover_image:
            for c in course_list:
                if c.get("cover_image"):
                    cover_image = c["cover_image"]
                    break
        group_list.append({
            "id": gid,
            "name": group.name if group else "未知分组",
            "cover_image": cover_image,
            "course_count": len(course_list),
            "is_enrolled": is_enrolled,
            "uploader_id": group.uploader_id if group else None,
            "courses": course_list,
        })

    # 按名称排序
    group_list.sort(key=lambda g: g["name"].lower())
    standalone_courses.sort(key=lambda c: c["name"].lower())

    return {
        "code": 200,
        "data": {
            "groups": group_list,
            "standalone_courses": standalone_courses,
        }
    }


@router.get("/courses/{course_id}", response_model=dict)
def get_course(course_id: str, db: Session = Depends(get_db)):
    """获取课程详情（包含章节列表）"""
    course = course_service.get_course_by_id(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    # 加载章节
    chapters = db.query(CourseChapter).filter(
        CourseChapter.course_id == course_id
    ).order_by(CourseChapter.sort_order).all()
    chapter_count = len(chapters)
    total_duration = sum(c.duration or 0 for c in chapters)
    # 构建完整的 course 响应
    resp = CourseResponse.model_validate(course).model_dump()
    resp["chapters"] = [CourseChapterResponse.model_validate(c).model_dump() for c in chapters]
    resp["chapter_count"] = chapter_count
    resp["total_duration"] = total_duration
    return {
        "code": 200,
        "message": "success",
        "data": resp
    }


@router.get("/courses/{course_id}/player-data", response_model=dict)
def get_course_player_data(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取播放页完整数据（含文件夹分组+章节进度）"""
    course = course_service.get_course_by_id(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    # 选课校验（按课程组）
    from app.models.enrollment import CourseEnrollment
    from sqlalchemy import exists as sa_exists
    is_enrolled = True
    if current_user.role != 'admin':
        group_id = course.course_group_id
        if not group_id:
            # 没有分组：检查该课程自身的选课记录
            is_enrolled = db.query(sa_exists().where(
                CourseEnrollment.user_id == current_user.id,
                CourseEnrollment.course_id == course_id,
            )).scalar() or False
        else:
            # 有分组：检查该组下是否有已选课程
            is_enrolled = db.query(sa_exists().where(
                CourseEnrollment.user_id == current_user.id,
                CourseEnrollment.course_id.in_(
                    db.query(Course.id).filter(
                        Course.course_group_id == group_id,
                        Course.is_deleted == False,
                    )
                ),
            )).scalar() or False

    # 未选课→只返回课程基本信息，不泄露章节内容
    if not is_enrolled:
        course_resp = CourseResponse.model_validate(course)
        setattr(course_resp, 'chapters', [])
        setattr(course_resp, 'chapter_count', 0)
        setattr(course_resp, 'total_duration', 0)
        data = CoursePlayerData(course=course_resp, folders=[])
        result = data.model_dump()
        result['is_enrolled'] = False
        return {"code": 200, "message": "请先选课", "data": result}

    # 构建 course 响应（含章节列表）
    _thumbnail_backlog_started = False
    course_resp = CourseResponse.model_validate(course)
    chapters_all = db.query(CourseChapter).filter(
        CourseChapter.course_id == course_id
    ).order_by(CourseChapter.sort_order).all()
    setattr(course_resp, 'chapters', [ChapterBrief.model_validate(c) for c in chapters_all])
    setattr(course_resp, 'chapter_count', len(chapters_all))
    setattr(course_resp, 'total_duration', sum(c.duration or 0 for c in chapters_all))

    # 获取文件夹分组
    folders = db.query(CourseFolder).filter(
        CourseFolder.course_id == course_id
    ).order_by(CourseFolder.sort_order).all()

    # 为每个文件夹获取章节及其进度
    folder_list = []
    for f in folders:
        chapters_in_folder = db.query(CourseChapter).filter(
            CourseChapter.course_id == course_id,
            CourseChapter.folder_id == f.id
        ).order_by(CourseChapter.sort_order).all()

        chapter_list = []
        for ch in chapters_in_folder:
            # 查当前用户对该章节的进度
            prog = db.query(CourseProgress).filter(
                CourseProgress.course_id == course_id,
                CourseProgress.chapter_id == ch.id,
                CourseProgress.user_id == current_user.id
            ).first()
            ch_data = ChapterWithProgress(
                id=ch.id,
                name=ch.name,
                file_name=ch.file_name,
                file_path=ch.file_path or "",
                duration=ch.duration or 0,
                sort_order=ch.sort_order,
                progress=ChapterProgressBrief.model_validate(prog) if prog else None,
                thumbnail_url=None
            )
            # 仅检查缓存中已有的缩略图（避免同步调用ffmpeg导致卡死）
            thumb = None
            if ch.file_path and os.path.exists(ch.file_path):
                from app.utils.video_utils import _get_chapter_thumb_path
                thumb_path = _get_chapter_thumb_path(ch.id)
                if os.path.exists(thumb_path):
                    thumb = f"/api/v1/thumbnails/{ch.id}.jpg"
            elif ch.file_path and ch.file_path.startswith("plugin:"):
                thumb = get_chapter_thumbnail(ch.id)
                if not thumb and not _thumbnail_backlog_started:
                    _thumbnail_backlog_started = True
                    _trigger_background_thumbnails(course_id)
            if thumb:
                ch_data.thumbnail_url = thumb
            chapter_list.append(ch_data)

        folder_list.append(FolderWithChapters(
            id=f.id,
            label=f.label or f.folder_path.rsplit("/", 1)[-1],
            folder_path=f.folder_path,
            sort_order=f.sort_order,
            chapters=chapter_list
        ))

    # 处理没有 folder_id 的章节（归入"未分组"）
    ungrouped_chapters = [c for c in chapters_all if c.folder_id is None]
    if ungrouped_chapters:
        ungrouped_list = []
        for ch in ungrouped_chapters:
            prog = db.query(CourseProgress).filter(
                CourseProgress.course_id == course_id,
                CourseProgress.chapter_id == ch.id,
                CourseProgress.user_id == current_user.id
            ).first()
            ch_data = ChapterWithProgress(
                id=ch.id,
                name=ch.name,
                file_name=ch.file_name,
                file_path=ch.file_path or "",
                duration=ch.duration or 0,
                sort_order=ch.sort_order,
                progress=ChapterProgressBrief.model_validate(prog) if prog else None,
                thumbnail_url=None
            )
            # 仅检查缓存中已有的缩略图（避免同步调用ffmpeg导致卡死）
            thumb = None
            if ch.file_path and os.path.exists(ch.file_path):
                from app.utils.video_utils import _get_chapter_thumb_path
                thumb_path = _get_chapter_thumb_path(ch.id)
                if os.path.exists(thumb_path):
                    thumb = f"/api/v1/thumbnails/{ch.id}.jpg"
            elif ch.file_path and ch.file_path.startswith("plugin:"):
                thumb = get_chapter_thumbnail(ch.id)
                if not thumb and not _thumbnail_backlog_started:
                    _thumbnail_backlog_started = True
                    _trigger_background_thumbnails(course_id)
            if thumb:
                ch_data.thumbnail_url = thumb
            ungrouped_list.append(ch_data)
        folder_list.insert(0, FolderWithChapters(
            id="__ungrouped",
            label="未分组",
            sort_order=-1,
            chapters=ungrouped_list
        ))

    data = CoursePlayerData(course=course_resp, folders=folder_list)
    result = data.model_dump()
    result['is_enrolled'] = is_enrolled
    return {
        "code": 200,
        "message": "success",
        "data": result
    }


@router.post("/courses", response_model=dict, dependencies=[Depends(require_admin)])
def create_course(
    data: CourseCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """创建课程（管理员）"""
    course = Course(
        name=data.name,
        description=data.description,
        subject_id=data.subject_id,
        category_id=data.category_id,
        cover_image=data.cover_image,
        sort_order=data.sort_order,
        thumbnail_path=data.thumbnail_path,
        course_group_id=data.course_group_id,
        uploader_id=admin.id
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    db_log(db, level="INFO", category="DATABASE", message=f"创建课程: {data.name}", detail={"course_id": course.id}, user_id=admin.id)
    return {
        "code": 200,
        "message": "课程创建成功",
        "data": CourseResponse.model_validate(course).model_dump()
    }


@router.put("/courses/{course_id}", response_model=dict, dependencies=[Depends(require_admin)])
def update_course(
    course_id: str,
    data: CourseUpdate,
    db: Session = Depends(get_db)
):
    """更新课程（管理员）"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    if data.name is not None:
        course.name = data.name
    if data.description is not None:
        course.description = data.description
    if data.subject_id is not None:
        course.subject_id = data.subject_id
    if data.category_id is not None:
        course.category_id = data.category_id
    if data.cover_image is not None:
        course.cover_image = data.cover_image
    if data.sort_order is not None:
        course.sort_order = data.sort_order
    if data.thumbnail_path is not None:
        course.thumbnail_path = data.thumbnail_path
    if data.course_group_id is not None:
        course.course_group_id = data.course_group_id if data.course_group_id != "" else None
    db.commit()
    db.refresh(course)
    db_log(db, level="INFO", category="DATABASE", message=f"更新课程: {course.name}", detail={"course_id": course.id})
    return {
        "code": 200,
        "message": "课程更新成功",
        "data": CourseResponse.model_validate(course).model_dump()
    }


@router.delete("/courses/{course_id}", response_model=dict, dependencies=[Depends(require_admin)])
def delete_course(
    course_id: str,
    db: Session = Depends(get_db)
):
    """删除课程（软删除）"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    course.is_deleted = True
    db.commit()
    db_log(db, level="WARNING", category="DATABASE", message=f"删除课程: {course.name}", detail={"course_id": course.id})
    return {"code": 200, "message": "课程已删除"}


@router.post("/courses/scan", response_model=dict, dependencies=[Depends(require_admin)])
def scan_courses(
    request: ScanRequest = None,
    db: Session = Depends(get_db)
):
    """触发文件扫描（管理员）- 提交到任务队列"""
    folder_path = request.folder_path if request else None

    # 创建扫描任务
    task = ScanTask(
        folder_path=folder_path,
        scan_type="folder" if folder_path else "full",
        status="pending",
        message="等待执行...",
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # 后台执行
    import threading
    from app.api.v1.scan_tasks import _run_scan
    thread = threading.Thread(
        target=_run_scan,
        args=(task.id, task.scan_type, folder_path, None),
        daemon=True,
    )
    thread.start()

    return {
        "code": 200,
        "message": "扫描任务已提交",
        "data": {
            "task_id": task.id,
            "status": "pending",
            "message": "扫描任务已加入队列",
        }
    }


@router.post("/courses/{course_id}/scan", response_model=dict, dependencies=[Depends(require_admin)])
def scan_single_course(
    course_id: str,
    db: Session = Depends(get_db)
):
    """扫描单门课程的视频文件夹（管理员）- 提交到任务队列"""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    # 创建扫描任务
    task = ScanTask(
        scan_type="course",
        target_id=course_id,
        target_name=course.name,
        status="pending",
        message=f"即将扫描课程: {course.name}",
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # 后台执行
    from app.api.v1.scan_tasks import _run_scan
    thread = threading.Thread(
        target=_run_scan,
        args=(task.id, "course", None, course_id),
        daemon=True,
    )
    thread.start()

    return {
        "code": 200,
        "message": "扫描任务已提交",
        "data": {
            "task_id": task.id,
            "status": "pending",
            "target_name": course.name,
            "message": f"课程 [{course.name}] 扫描已加入队列",
        }
    }


@router.get("/courses/{course_id}/stream")
def stream_video(
    course_id: str,
    request: Request,
    chapter_id: Optional[str] = None,
    db: Session = Depends(get_db),
    background_tasks: BackgroundTasks = None
):
    """视频流播放（支持按章节播放）"""
    if chapter_id:
        return video_service.get_chapter_video_stream(db, chapter_id, request.headers.get("range"), background_tasks)
    return video_service.get_video_stream(db, course_id, request.headers.get("range"))


@router.get("/chapters/{chapter_id}/sprite")
def get_chapter_sprite(
    chapter_id: str,
    db: Session = Depends(get_db),
):
    """获取章节视频的 seek bar 预览雪碧图元数据（url / number / column）。"""
    sprite = video_service.get_chapter_sprite(db, chapter_id)
    if not sprite:
        raise HTTPException(status_code=404, detail="无法生成预览截图")
    return {"code": 200, "data": sprite}


@router.get("/courses/{course_id}/chapters/{chapter_id}/playlist")
def get_chapter_playlist(
    course_id: str,
    chapter_id: str,
    quality: int = Query(0, description="画质: 0=主播放列表(自动), 1=480p, 2=720p, 3=1080p"),
    db: Session = Depends(get_db),
):
    """获取插件源章节的代理 HLS 播放列表。

    quality=0 返回多码率主播放列表（Master Playlist），
    quality=1/2/3 返回单码率代理播放列表。
    """
    m3u8_text = video_service.get_chapter_proxied_playlist(db, course_id, chapter_id, quality=quality)
    if not m3u8_text:
        raise HTTPException(status_code=404, detail="不支持该章节的 HLS 播放")
    return Response(
        content=m3u8_text,
        media_type="application/vnd.apple.mpegurl",
        headers={
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "no-cache",
        }
    )

@router.get("/proxy/ts")
async def proxy_ts_segment(
    url: str = Query(..., description="Base64 编码的 ts/密钥 URL"),
    type: str = Query("ts", description="资源类型: ts/key"),
    request: Request = None,
):
    """代理 ts 分片或 HLS 密钥：绕过 CDN 防盗链/行为检测。"""
    try:
        resource_url = base64.urlsafe_b64decode(url.encode()).decode()
    except Exception:
        raise HTTPException(status_code=400, detail="无效的 URL 编码")
    if not resource_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="无效的资源地址")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
        ),
        "Referer": "https://p.bokecc.com/",
    }
    range_header = request.headers.get("range") if request else None
    if range_header:
        headers["Range"] = range_header
    # 复用连接池并流式转发。旧实现会为每个分片重新握手，并且必须完整
    # 下载分片后才向播放器返回第一个字节。
    client = get_media_proxy_client()
    upstream_request = client.build_request("GET", resource_url, headers=headers)
    try:
        resp = await client.send(upstream_request, stream=True)
        resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        await e.response.aclose()
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"获取资源失败: {e}",
        )
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"请求资源超时或失败: {e}")

    # CC hlskey 返回 32 字节，CC 定制 hls.js 可正确解析，保持原样透传
    # 标准 AES-128 解密不可用，见 analyze_key.py 分析

    resp_headers = {
        "Content-Type": "application/octet-stream" if type == "key" else resp.headers.get("content-type", "video/MP2T"),
        "Access-Control-Allow-Origin": "*",
        # 动态密钥每次都从上游重新获取，禁止浏览器和中间节点复用。
        "Cache-Control": "no-store, no-cache, must-revalidate" if type == "key" else "private, max-age=3600",
    }
    for upstream_name, downstream_name in (
        ("content-length", "Content-Length"),
        ("content-range", "Content-Range"),
        ("accept-ranges", "Accept-Ranges"),
        ("etag", "ETag"),
        ("last-modified", "Last-Modified"),
    ):
        if upstream_name in resp.headers:
            resp_headers[downstream_name] = resp.headers[upstream_name]

    return StreamingResponse(
        resp.aiter_bytes(chunk_size=256 * 1024),
        status_code=resp.status_code,
        headers=resp_headers,
        background=BackgroundTask(resp.aclose),
    )


@router.get("/proxy/cc-player", response_class=HTMLResponse)
def get_cc_player_page(
    vid: str = Query(...),
    siteid: str = Query(...),
    vc: str = Query(...),
    autostart: bool = Query(True),
    divid: str = Query("cc-player-container"),
):
    """返回 CC 播放器 HTML 页面（用于 iframe 嵌入）。

    Args:
        vid: CC 视频 ID
        siteid: CC 站点 ID（来自插件常量）
        vc: CC 鉴权参数（userId:enrollId）
        autostart: 是否自动播放
        divid: 播放器容器 ID
    """
    playerid = "7ED41A33655BEB0E"  # CC 播放器模板 ID
    autostart_js = "true" if autostart else "false"
    html = f'''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CC视频播放</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: 100%; height: 100%; overflow: hidden; background: #000; }}
#cc-player {{ width: 100%; height: 100%; }}
</style>
</head>
<body>
<div id="cc-player"></div>
<script src="https://p.bokecc.com/js/newplayer/h5player-3.6.1.js"></script>
<script>
(function() {{
  var container = document.getElementById("cc-player");
  if (typeof createCCH5Player === "function") {{
    createCCH5Player({{
      parentNode: container,
      vid: "{vid}",
      siteid: "{siteid}",
      vc: "{vc}",
      playerid: "{playerid}",
      autoStart: {autostart_js},
      divid: "{divid}",
      width: "100%",
    }});
  }} else {{
    container.innerHTML = "<div style='color:#fff;text-align:center;padding:40px'>CC播放器加载失败</div>";
  }}
}})();
</script>
</body>
</html>'''
    return html


def _normalize_aes_key(data: bytes) -> bytes:
    """将 CC 可能非标准的 AES-128 密钥转成标准 16 字节。"""
    if len(data) == 16:
        return data
    try:
        text = data.decode("ascii").strip()
        if len(text) == 32:
            import binascii
            return binascii.unhexlify(text)
        import base64 as _b64
        return _b64.b64decode(text)[:16]
    except Exception:
        pass
    return data[:16].ljust(16, b"\x00")


@router.put("/courses/{course_id}/progress", response_model=dict)
def update_course_progress(
    course_id: str,
    progress_data: ProgressCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新播放进度"""
    chapter_id = progress_data.chapter_id
    result = progress_service.update_progress(
        db, course_id, progress_data.position,
        user_id=current_user.id, chapter_id=chapter_id,
        is_completed=progress_data.is_completed,
        played_seconds=progress_data.played_seconds
    )
    return {
        "code": 200,
        "message": "进度已更新",
        "data": result.model_dump()
    }


@router.get("/courses/{course_id}/progress", response_model=dict)
def get_progress(
    course_id: str,
    chapter_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取播放进度（支持按章节查询）"""
    progress = progress_service.get_progress(
        db, course_id, user_id=current_user.id, chapter_id=chapter_id
    )
    if not progress:
        return {
            "code": 200,
            "message": "success",
            "data": {
                "course_id": course_id,
                "chapter_id": chapter_id,
                "last_position": 0,
                "last_played_at": None,
                "is_completed": False,
                "progress_percent": 0,
                "completed_at": None
            }
        }
    return {
        "code": 200,
        "message": "success",
        "data": ProgressResponse(
            id=progress.id,
            course_id=progress.course_id,
            chapter_id=progress.chapter_id,
            is_completed=progress.is_completed,
            progress_percent=progress.progress_percent,
            last_position=progress.last_position,
            last_played_at=progress.last_played_at,
            completed_at=progress.completed_at
        ).model_dump()
    }


@router.post("/courses/{course_id}/complete", response_model=dict)
def mark_course_completed(
    course_id: str,
    chapter_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """标记课程/章节为已完成"""
    result = progress_service.mark_completed(
        db, course_id, user_id=current_user.id, chapter_id=chapter_id
    )
    return {
        "code": 200,
        "message": "已标记为完成",
        "data": result.model_dump()
    }


@router.get("/folders", response_model=dict)
def get_folders(db: Session = Depends(get_db)):
    """获取所有文件夹名称"""
    folders = course_service.get_all_folder_names(db)
    return {
        "code": 200,
        "message": "success",
        "data": folders
    }


@router.get("/discover-folders", response_model=dict)
def discover_video_folders():
    """自动发现主机上的视频文件夹"""
    from app.services.scanner_service import discover_video_folders
    discovered = discover_video_folders()
    return {
        "code": 200,
        "message": "success",
        "data": [
            {"path": path, "description": desc}
            for path, desc in discovered
        ]
    }


@router.get("/browse-folder", response_model=dict)
def browse_folder(path: str = "", db: Session = Depends(get_db)):
    """
    浏览文件夹（支持统一编址 & 传统物理路径）。
    - 空路径：返回所有已配置的存储源作为根级入口
    - /<alias>/...：解析别名后浏览实际目录
    - 其他：当作传统文件系统路径处理（向后兼容）
    """
    import os

    # ── 空路径：返回存储源根级入口 ──
    if not path:
        sources = list_storage_sources(db)
        items = []
        for s in sources:
            if s["is_mounted"]:
                items.append({
                    "name": f"{s['alias']}: {s['name']}",
                    "path": s["unified_path"],
                    "type": "drive",
                    "source_type": s["type"],
                    "source_id": s["id"],
                })
        return {
            "code": 200,
            "message": "success",
            "data": {
                "current_path": "",
                "parent_path": "",
                "items": items,
            }
        }

    # ── 统一编址路径：/alias/sub/path ──
    if path.startswith("/"):
        parts = path.lstrip("/").split("/", 1)
        alias = parts[0]
        is_root_alias = len(parts) == 1 or not parts[1]

        real = resolve_alias_path(path, db)

        # ── 如果别名不在本地/WebDAV, 尝试查找插件源 ──
        if real is None:
            return _browse_plugin_source(path, alias, is_root_alias, db)

        if not os.path.isdir(real):
            return {"code": 400, "message": "存储路径未挂载或不存在", "data": None}

        # 列出子文件夹
        items = []
        try:
            for entry in os.listdir(real):
                entry_path = os.path.join(real, entry)
                if os.path.isdir(entry_path):
                    if entry.startswith('.') or entry.startswith('$'):
                        continue
                    items.append({
                        "name": entry,
                        "path": f"{path.rstrip('/')}/{entry}",
                        "type": "folder",
                    })
        except PermissionError:
            return {"code": 403, "message": "没有访问权限", "data": None}

        items.sort(key=lambda x: x["name"].lower())

        # 计算父级路径
        parent_path = ""
        if path.rstrip("/").count("/") > 1:
            parent_path = path.rstrip("/").rsplit("/", 1)[0]
        elif not is_root_alias:
            parent_path = f"/{alias}"

        return {
            "code": 200,
            "message": "success",
            "data": {
                "current_path": path,
                "parent_path": parent_path,
                "items": items,
            }
        }

    # ── 传统路径（向后兼容） ──
    if not os.path.exists(path):
        return {"code": 404, "message": "路径不存在", "data": None}
    if not os.path.isdir(path):
        return {"code": 400, "message": "路径不是文件夹", "data": None}

    parent_path = os.path.dirname(path)
    if parent_path == path:
        parent_path = ""

    items = []
    try:
        for item in os.listdir(path):
            item_path = os.path.join(path, item)
            if os.path.isdir(item_path):
                if item.startswith('.') or item.startswith('$'):
                    continue
                items.append({
                    "name": item,
                    "path": item_path,
                    "type": "folder"
                })
    except PermissionError:
        return {"code": 403, "message": "没有访问权限", "data": None}

    items.sort(key=lambda x: x["name"].lower())
    return {
        "code": 200,
        "message": "success",
        "data": {
            "current_path": path,
            "parent_path": parent_path,
            "items": items,
        }
    }


# ── 目录树构建辅助 ───────────────────────────────────────
def _build_lesson_directory_tree(lessons: list) -> dict:
    """从课时的 extra 信息构建完整目录树。

    优先级：
    1. 有 node_path（多层嵌套）→ 按完整路径链构建
    2. 有 group_title（单层分组）→ 按分组名构建
    3. 都没有 → 平铺到根目录

    返回字典结构：
      {None: [文件列表]}          # 平铺模式
      {"分组名": {None: [...]}}    # 单层分组模式
      {"一级目录": {"二级目录": {None: [...]}}}  # 多层嵌套模式

    None 为特殊 key，表示当前层级的文件列表。
    """
    has_node_path = any(
        (le.get("extra") or {}).get("node_path")
        for le in lessons
    )

    if has_node_path:
        tree: dict = {}
        for le in lessons:
            np = (le.get("extra") or {}).get("node_path") or []
            current = tree
            for part in np:
                current.setdefault(part, {})
                current = current[part]
            current.setdefault(None, []).append(le)
        return tree

    has_groups = any(
        (le.get("extra") or {}).get("group_title")
        for le in lessons
    )
    if has_groups:
        tree: dict = {}
        for le in lessons:
            g = (le.get("extra") or {}).get("group_title") or "其他"
            tree.setdefault(g, {}).setdefault(None, []).append(le)
        return tree

    # 平铺模式
    return {None: list(lessons)}


def _count_files_in_tree(node: dict) -> int:
    """递归统计目录树中的文件总数。"""
    count = len(node.get(None) or [])
    for key, child in node.items():
        if key is not None and isinstance(child, dict):
            count += _count_files_in_tree(child)
    return count


# ── 插件源虚拟文件夹浏览 ──────────────────────────────────
def _browse_plugin_source(
    path: str, alias: str, is_root_alias: bool, db: Session
) -> dict:
    """当别名匹配到 PluginBinding 时, 从缓存目录读取虚拟文件夹结构。"""
    binding = db.query(PluginBinding).filter(
        PluginBinding.is_enabled == True,
        (PluginBinding.display_name == alias) | (PluginBinding.plugin_key == alias),
    ).first()
    if not binding or not binding.catalog_cache:
        return {"code": 404, "message": f"别名 '{alias}' 未找到或未同步", "data": None}

    try:
        catalog = json.loads(binding.catalog_cache)
        courses = catalog.get("courses") or []
    except (json.JSONDecodeError, TypeError, AttributeError):
        return {"code": 500, "message": "课程目录缓存损坏", "data": None}

    # 计算子路径
    parts = path.lstrip("/").split("/")
    sub_parts = parts[1:]  # 去掉别名后的部分

    # ── 课程根目录：列出已同步的课程 ──
    if not sub_parts or not sub_parts[0]:
        items = []
        for c in courses:
            cname = c.get("title") or c.get("external_id") or "未命名课程"
            items.append({
                "name": cname,
                "path": f"/{alias}/{cname}",
                "type": "folder",
            })
        items.sort(key=lambda x: x["name"].lower())
        return {
            "code": 200,
            "message": "success",
            "data": {
                "current_path": path,
                "parent_path": "",
                "items": items,
            }
        }

    # ── 课程层级 ──
    course_name = sub_parts[0]
    # 尝试精确匹配，退回到包含匹配
    course = None
    for c in courses:
        if c.get("title") == course_name:
            course = c
            break
    if not course:
        for c in courses:
            cname = c.get("title") or ""
            if course_name in cname or cname in course_name:
                course = c
                break
    if not course:
        return {"code": 404, "message": f"课程 '{course_name}' 未找到", "data": None}

    lessons = course.get("lessons") or []

    # 从课时构建完整目录树（支持 node_path 多层嵌套 / group_title 单层 / 平铺）
    tree = _build_lesson_directory_tree(lessons)

    # 课程名之后的路径部分，用于在树中导航
    remaining = sub_parts[1:]

    # 导航到目标目录节点
    current = tree
    for part in remaining:
        if isinstance(current, dict) and part in current and current[part] is not None:
            current = current[part]
        else:
            return {"code": 404, "message": f"目录 '{part}' 未找到", "data": None}

    # 列出当前目录内容
    items = []
    # 子文件夹
    for key in sorted([k for k in current if k is not None], key=str.lower):
        child = current[key]
        items.append({
            "name": key,
            "path": f"/{alias}/{course_name}/{'/'.join(remaining + [key])}",
            "type": "folder",
            "item_count": _count_files_in_tree(child),
        })
    # 文件
    for le in sorted(current.get(None) or [], key=lambda x: (x.get("title") or "").lower()):
        ltitle = le.get("title") or le.get("external_id") or "未命名课时"
        items.append({
            "name": ltitle,
            "path": f"/{alias}/{course_name}/{'/'.join(remaining + [ltitle])}",
            "type": "file",
            "duration": le.get("duration"),
        })

    # 父路径
    parent_parts = parts[:-1] if len(parts) > 1 else [""]
    parent_path = "/" + "/".join(parent_parts)

    return {
        "code": 200,
        "message": "success",
        "data": {
            "current_path": path,
            "parent_path": parent_path.rstrip("/") or "",
            "items": items,
        }
    }


@router.get("/courses/{course_id}/cover-url")
def get_course_cover_url(course_id: str, db: Session = Depends(get_db)):
    """返回课程封面URL（不存在封面时返回null）"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    return {"code": 200, "data": {"cover_image": course.cover_image}}


@router.post("/courses/{course_id}/cover", response_model=dict, dependencies=[Depends(require_admin)])
async def upload_course_cover(
    course_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """上传课程封面（管理员）"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    os.makedirs(COURSE_COVERS_DIR, exist_ok=True)
    cover_filename = f"{course_id}.jpg"
    cover_path = os.path.join(COURSE_COVERS_DIR, cover_filename)

    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件过大，最大10MB")

    with open(cover_path, "wb") as f:
        f.write(contents)

    cover_url = f"/api/v1/courses/covers/{cover_filename}"
    course.cover_image = cover_url
    db.commit()

    return {
        "code": 200,
        "message": "封面上传成功",
        "data": {"cover_image": cover_url}
    }


@router.get("/courses/covers/{filename}")
def get_course_cover(filename: str):
    """获取课程封面图片"""
    cover_path = os.path.join(COURSE_COVERS_DIR, filename)
    if os.path.exists(cover_path):
        return FileResponse(
            cover_path,
            media_type="image/jpeg",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"}
        )
    raise HTTPException(status_code=404, detail="封面不存在")


@router.get("/thumbnails/{filename}")
def get_thumbnail(filename: str):
    """获取视频缩略图"""
    import os
    thumb_path = os.path.join(THUMBNAIL_DIR, filename)
    if os.path.exists(thumb_path):
        return FileResponse(thumb_path, media_type="image/jpeg")
    raise HTTPException(status_code=404, detail="缩略图不存在")


@router.post("/courses/{course_id}/cover", response_model=dict, dependencies=[Depends(require_admin)])
async def upload_course_cover(
    course_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """上传课程封面（管理员）"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    os.makedirs(COURSE_COVERS_DIR, exist_ok=True)
    cover_filename = f"{course_id}.jpg"
    cover_path = os.path.join(COURSE_COVERS_DIR, cover_filename)

    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件过大，最大10MB")

    with open(cover_path, "wb") as f:
        f.write(contents)

    cover_url = f"/api/v1/courses/covers/{cover_filename}"
    course.cover_image = cover_url
    db.commit()

    return {
        "code": 200,
        "message": "封面上传成功",
        "data": {"cover_image": cover_url}
    }


@router.get("/courses/covers/{filename}")
def get_course_cover(filename: str):
    """获取课程封面图片"""
    cover_path = os.path.join(COURSE_COVERS_DIR, filename)
    if os.path.exists(cover_path):
        return FileResponse(
            cover_path,
            media_type="image/jpeg",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"}
        )
    raise HTTPException(status_code=404, detail="封面不存在")


@router.get("/thumbnails/{filename}")
def get_thumbnail(filename: str):
    """获取视频缩略图"""
    import os
    thumb_path = os.path.join(THUMBNAIL_DIR, filename)
    if os.path.exists(thumb_path):
        return FileResponse(thumb_path, media_type="image/jpeg")
    raise HTTPException(status_code=404, detail="缩略图不存在")
