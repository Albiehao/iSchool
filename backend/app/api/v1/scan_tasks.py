"""通用任务管理 API（扫描/雪碧图生成等）"""
import threading
import logging
import json
import os
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.core.auth import require_admin
from app.models.user import User
from app.models.scan_task import ScanTask
from app.models.course_group import CourseGroup
from app.models.course import Course
from app.models.course_folder import CourseFolder
from app.models.course_chapter import CourseChapter
from app.models.plugin_binding import PluginBinding
from app.services import scanner_service
from app.services import course_group_service
from app.services import log_service

router = APIRouter(prefix="/scan-tasks", tags=["任务管理"], dependencies=[Depends(require_admin)])


class TaskSubmit(BaseModel):
    task_type: str = "scan"  # scan / sprite
    folder_path: Optional[str] = None
    scan_type: str = "folder"  # folder / course_group / full / course (仅 scan 任务)
    target_id: Optional[str] = None  # course_group_id / course_id / chapter_id
    target_name: Optional[str] = None


class GenerateSpriteRequest(BaseModel):
    chapter_id: str
    course_id: str
    chapter_name: Optional[str] = None


class ScanTaskResponse(BaseModel):
    id: str
    status: str
    progress: int
    message: str
    scan_type: str = "folder"
    target_id: Optional[str] = None
    target_name: Optional[str] = None
    folder_path: Optional[str]
    total_files: int
    scanned_files: int
    new_added: int
    updated: int
    deleted: int
    errors: list[str]
    scan_phase: str = ""
    thread_progress: list = []
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None

    class Config:
        from_attributes = True


def _task_to_dict(task: ScanTask) -> dict:
    errors_list = []
    if task.errors:
        errors_list = [e for e in task.errors.split("\n") if e.strip()]
    params = {}
    if task.task_params:
        try:
            params = json.loads(task.task_params)
        except (json.JSONDecodeError, TypeError):
            params = {}
    return {
        "id": task.id,
        "status": task.status,
        "progress": task.progress,
        "message": task.message or "",
        "task_type": task.task_type or "scan",
        "scan_type": task.scan_type or "folder",
        "target_id": task.target_id,
        "target_name": task.target_name,
        "task_params": params,
        "folder_path": task.folder_path,
        "total_files": task.total_files,
        "scanned_files": task.scanned_files,
        "new_added": task.new_added,
        "updated": task.updated,
        "deleted": task.deleted,
        "errors": errors_list,
        "scan_phase": task.scan_phase or "",
        "thread_progress": json.loads(task.thread_progress) if task.thread_progress else [],
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
    }


@router.post("", response_model=dict)
def submit_scan(data: TaskSubmit, db: Session = Depends(get_db)):
    """提交一个后台任务（扫描/雪碧图等）"""
    if data.task_type == "scan":
        # 根据 scan_type 预填任务信息
        target_name = data.target_name
        if data.scan_type == "course_group" and data.target_id and not target_name:
            group = db.query(CourseGroup).filter(CourseGroup.id == data.target_id).first()
            if group:
                target_name = group.name

        if data.scan_type == "course" and data.target_id and not target_name:
            course = db.query(Course).filter(Course.id == data.target_id).first()
            if course:
                target_name = course.name

        if data.scan_type == "full":
            group_count = db.query(CourseGroup).count()
            msg = f"即将全量扫描 {group_count} 个课程组..."
        elif data.scan_type == "course_group" and target_name:
            msg = f"即将扫描课程组: {target_name}"
        elif data.scan_type == "course" and target_name:
            msg = f"即将扫描课程: {target_name}"
        else:
            msg = "等待执行..."
    else:
        target_name = data.target_name
        msg = f"任务已提交: {data.task_type}"

    task = ScanTask(
        task_type=data.task_type,
        folder_path=data.folder_path,
        scan_type=data.scan_type if data.task_type == "scan" else "",
        target_id=data.target_id,
        target_name=target_name,
        status="pending",
        message=msg,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # 在后台线程中执行
    thread = threading.Thread(
        target=_run_task,
        args=(task.id,),
        daemon=True,
    )
    thread.start()

    return {"code": 200, "message": "任务已提交", "data": _task_to_dict(task)}


@router.get("", response_model=dict)
def list_tasks(db: Session = Depends(get_db)):
    """获取所有扫描任务（按时间倒序）"""
    tasks = db.query(ScanTask).order_by(ScanTask.created_at.desc()).limit(50).all()
    return {
        "code": 200,
        "data": {
            "items": [_task_to_dict(t) for t in tasks],
            "total": len(tasks),
        }
    }


@router.get("/{task_id}", response_model=dict)
def get_task(task_id: str, db: Session = Depends(get_db)):
    """获取单个扫描任务详情"""
    task = db.query(ScanTask).filter(ScanTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"code": 200, "data": _task_to_dict(task)}


@router.post("/generate-sprite", response_model=dict)
def generate_sprite(data: GenerateSpriteRequest, db: Session = Depends(get_db)):
    """提交雪碧图生成任务"""
    chapter = db.query(CourseChapter).filter(CourseChapter.id == data.chapter_id).first()
    chapter_name = data.chapter_name or (chapter.name if chapter else "")
    course_name = ""
    if data.course_id:
        course = db.query(Course).filter(Course.id == data.course_id).first()
        if course:
            course_name = course.name

    task = ScanTask(
        task_type="sprite",
        target_id=data.chapter_id,
        target_name=f"{course_name} / {chapter_name}" if course_name else chapter_name,
        status="pending",
        message=f"即将生成雪碧图: {chapter_name}",
        task_params=json.dumps({"chapter_id": data.chapter_id, "course_id": data.course_id}),
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    thread = threading.Thread(target=_run_task, args=(task.id,), daemon=True)
    thread.start()

    return {"code": 200, "message": "雪碧图生成任务已提交", "data": _task_to_dict(task)}


@router.delete("/{task_id}", response_model=dict)
def delete_task(task_id: str, db: Session = Depends(get_db)):
    """删除扫描任务记录"""
    task = db.query(ScanTask).filter(ScanTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    db.delete(task)
    db.commit()
    return {"code": 200, "message": "任务已删除"}


# ── 后台任务执行 ──────────────────────────────────────

def _run_task(task_id: str):
    """通用任务分发器：根据 task_type 调度到对应的执行函数"""
    from app.core.database import SessionLocal
    db = SessionLocal()
    try:
        task = db.query(ScanTask).filter(ScanTask.id == task_id).first()
        if not task:
            return

        task.status = "running"
        task.started_at = datetime.now(timezone.utc)
        db.commit()

        if task.task_type == "sprite":
            _run_sprite_generation(db, task)
        else:
            # 默认扫描逻辑
            _run_scan(db, task)

    except Exception as e:
        try:
            task = db.query(ScanTask).filter(ScanTask.id == task_id).first()
            if task:
                task.status = "failed"
                task.message = str(e)
                task.completed_at = datetime.now(timezone.utc)
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


def _run_sprite_generation(db, task: ScanTask):
    """后台执行雪碧图生成"""
    params = {}
    if task.task_params:
        try:
            params = json.loads(task.task_params)
        except (json.JSONDecodeError, TypeError):
            params = {}
    chapter_id = params.get("chapter_id", task.target_id)
    course_id = params.get("course_id", "")

    if not chapter_id:
        task.status = "failed"
        task.message = "缺少章节 ID"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        return

    task.message = "正在准备生成雪碧图..."
    db.commit()

    try:
        from app.utils.video_utils import generate_video_sprite, _ensure_thumbnail_dir

        # 查章节
        chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
        if not chapter:
            task.status = "failed"
            task.message = f"章节不存在: {chapter_id}"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            return

        duration = chapter.duration or 600
        file_path = chapter.file_path

        input_source = None
        headers = None
        sprite_url = None

        if file_path and file_path.startswith("plugin:"):
            # 插件源：解析 media 获取 m3u8 URL
            try:
                import json as _json
                from app.services import plugin_service
                from app.plugins import RemoteLesson

                ref_data = _json.loads(file_path[7:])
                binding = db.query(PluginBinding).filter(
                    PluginBinding.id == ref_data["binding_id"]
                ).first()
                if binding:
                    lesson = RemoteLesson(
                        external_id=ref_data.get("lesson_id", ""),
                        title=ref_data.get("title", ""),
                        media_ref=ref_data.get("media_ref", {}),
                    )
                    media, _ = plugin_service.resolve_media(db, binding, lesson, include_playlist=False)
                    input_source = media.url
                    headers = media.headers
            except Exception as e:
                task.status = "failed"
                task.message = f"解析插件视频地址失败: {str(e)[:200]}"
                task.completed_at = datetime.now(timezone.utc)
                db.commit()
                return
        elif file_path and os.path.exists(file_path):
            input_source = file_path
        else:
            task.status = "failed"
            task.message = "视频文件不存在"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            return

        if not input_source:
            task.status = "failed"
            task.message = "无法获取视频源"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            return

        task.message = "正在生成雪碧图..."
        task.progress = 50
        db.commit()

        sprite_url = generate_video_sprite(input_source, chapter_id, duration=duration, headers=headers)

        if sprite_url:
            task.status = "completed"
            task.progress = 100
            task.message = "雪碧图生成完成"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
        else:
            task.status = "failed"
            task.message = "雪碧图生成失败（ffmpeg 返回空）"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
    except Exception as e:
        task.status = "failed"
        task.message = f"雪碧图生成异常: {str(e)[:300]}"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()


def _run_scan(db, task: ScanTask):
    """在后台线程中执行扫描并更新任务进度（原有逻辑）"""
    scan_type = task.scan_type or "folder"
    target_id = task.target_id
    folder_path = task.folder_path

    if scan_type == "course_group":
        _run_course_group_scan(db, task, target_id)
    elif scan_type == "course":
        _run_course_scan(db, task, target_id)
    elif scan_type == "full":
        _run_full_scan(db, task)
    else:
        _run_folder_scan(db, task, folder_path)


def _run_folder_scan(db, task, folder_path):
    """执行文件夹扫描（原实现）"""
    task.message = "正在收集文件列表..."
    db.commit()

    # 第一遍：统计总文件数
    try:
        total = scanner_service.count_video_files(folder_path)
        task.total_files = total
        task.message = f"共发现 {total} 个视频文件，开始处理..."
        db.commit()
    except Exception as e:
        task.status = "failed"
        task.message = f"文件统计失败: {str(e)}"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        return

    scanned = [0]
    new_added = [0]
    updated = [0]
    deleted = [0]
    error_list = []

    def progress_callback(current: int, total: int, msg: str):
        pct = int(current / total * 100) if total > 0 else 0
        scanned[0] = current
        task.progress = pct
        task.scanned_files = current
        task.message = msg
        try:
            db.commit()
        except Exception:
            pass

    try:
        result = scanner_service.scan_folder_with_progress(
            db, folder_path,
            progress_callback=progress_callback,
            total_files=total,
        )
        new_added[0] = result.new_added
        updated[0] = result.updated
        deleted[0] = result.deleted
        error_list = result.errors
    except Exception as e:
        task.status = "failed"
        task.message = f"扫描失败: {str(e)}"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        return

    task.status = "completed"
    task.progress = 100
    task.scanned_files = scanned[0]
    task.message = f"扫描完成：新增 {new_added[0]}，更新 {updated[0]}，删除 {deleted[0]}"
    task.new_added = new_added[0]
    task.updated = updated[0]
    task.deleted = deleted[0]
    if error_list:
        task.errors = "\n".join(error_list)
    task.completed_at = datetime.now(timezone.utc)
    db.commit()


def _run_course_group_scan(db, task, target_id):
    """执行课程组扫描（两阶段 + 多线程进度）"""
    logger = logging.getLogger(__name__)

    if not target_id:
        task.status = "failed"
        task.message = "未指定课程组 ID"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        return

    task.message = "正在统计视频总数..."
    db.commit()

    # 检查是否插件源课程组
    _folder_row = db.query(CourseFolder.folder_path).join(
        Course, CourseFolder.course_id == Course.id
    ).filter(
        Course.course_group_id == target_id,
        Course.is_deleted == False,
    ).first()
    if _folder_row and _folder_row[0]:
        _alias = _folder_row[0].strip("/").split("/")[0]
        if _alias:
            _pb = db.query(PluginBinding).filter(
                PluginBinding.is_enabled == True,
                (PluginBinding.display_name == _alias) | (PluginBinding.plugin_key == _alias),
            ).first()
            if _pb:
                task.status = "completed"
                task.progress = 100
                task.message = f"插件源课程组 [{task.target_name}] 无需扫描，请通过「同步」来更新"
                task.completed_at = datetime.now(timezone.utc)
                db.commit()
                return

    # 先统计视频总数
    total_videos = course_group_service._count_group_videos(db, target_id)
    task.total_files = total_videos
    task.message = f"共发现 {total_videos} 个视频，开始处理..."
    task.scan_phase = "discovery"
    db.commit()
    log_service.db_log(db, "INFO", "SCAN",
                       f"课程组扫描开始 [{task.target_name}]，共 {total_videos} 个视频")

    def on_progress(current, total, thread_stats=None):
        """每视频进度回调（含线程统计）"""
        pct = int(current / total * 100) if total > 0 else 0
        task.progress = pct
        task.scanned_files = current
        task.message = f"正在处理 {current}/{total} 视频 ({pct}%)"
        if thread_stats:
            task.thread_progress = json.dumps(thread_stats)
        try:
            db.commit()
        except Exception:
            db.rollback()

    def on_phase(phase):
        """阶段切换回调"""
        task.scan_phase = phase
        try:
            db.commit()
        except Exception:
            db.rollback()

    try:
        result = course_group_service.scan_group_courses(
            db, target_id,
            progress_callback=on_progress,
            phase_callback=on_phase,
        )
        task.status = "completed"
        task.progress = 100
        task.scanned_files = result["total_scanned"]
        task.new_added = result["new_chapters"]
        task.deleted = result.get("deleted_chapters", 0)
        task.updated = result.get("updated_chapters", 0)
        task.message = f"扫描完成：新增 {result['new_chapters']} 个章节，处理 {result['total_scanned']} 个视频"
        log_service.db_log(db, "INFO", "SCAN", task.message)
        if result.get("errors"):
            task.errors = "\n".join(result["errors"])
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as e:
        task.status = "failed"
        task.message = f"课程组扫描失败: {str(e)}"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()


def _run_course_scan(db, task, target_id):
    """执行单门课程的文件夹扫描"""
    if not target_id:
        task.status = "failed"
        task.message = "未指定课程 ID"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        return

    course = db.query(Course).filter(Course.id == target_id).first()
    if not course:
        task.status = "failed"
        task.message = "课程不存在"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        return

    task.message = f"正在扫描课程: {course.name}"
    db.commit()

    try:
        result = course_group_service.scan_course_folders(db, course)
        task.status = "completed"
        task.progress = 100
        task.scanned_files = result["total_scanned"]
        task.new_added = result["new_chapters"]
        task.deleted = result.get("deleted_chapters", 0)
        task.updated = result.get("updated_chapters", 0)
        task.message = f"扫描完成：新增 {result['new_chapters']} 个章节，删除 {result.get('deleted_chapters', 0)} 个"
        if result.get("errors"):
            task.errors = "\n".join(result["errors"])
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as e:
        task.status = "failed"
        task.message = f"课程扫描失败: {str(e)}"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()


def _run_full_scan(db, task):
    """全量扫描：扫描所有课程组（逐视频进度）"""
    logger = logging.getLogger(__name__)
    groups = db.query(CourseGroup).order_by(CourseGroup.sort_order).all()
    total_groups = len(groups)
    if total_groups == 0:
        task.status = "completed"
        task.progress = 100
        task.message = "没有需要扫描的课程组"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        return

    # 过滤掉插件源课程组，并统计总视频数
    target_groups = []
    grand_total = 0
    skipped_plugin = 0
    for g in groups:
        # 通过 CourseFolder 路径前缀匹配 PluginBinding 来判断插件源
        _folder_row = db.query(CourseFolder.folder_path).join(
            Course, CourseFolder.course_id == Course.id
        ).filter(
            Course.course_group_id == g.id,
            Course.is_deleted == False,
        ).first()
        _is_plugin = False
        if _folder_row and _folder_row[0]:
            _alias = _folder_row[0].strip("/").split("/")[0]
            if _alias:
                _pb = db.query(PluginBinding).filter(
                    PluginBinding.is_enabled == True,
                    (PluginBinding.display_name == _alias) | (PluginBinding.plugin_key == _alias),
                ).first()
                if _pb:
                    _is_plugin = True
        if _is_plugin:
            skipped_plugin += 1
            logger.info("[扫描] 跳过插件源课程组: %s", g.name)
            continue
        target_groups.append(g)
        grand_total += course_group_service._count_group_videos(db, g.id)

    task.total_files = grand_total
    if grand_total == 0:
        task.status = "completed"
        task.progress = 100
        msg = "全量扫描完成：无视频需要处理"
        if skipped_plugin > 0:
            msg += f"（跳过 {skipped_plugin} 个插件源课程组）"
        task.message = msg
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        return

    task.message = f"共发现 {grand_total} 个视频，开始处理..."
    task.scan_phase = "discovery"
    db.commit()
    log_service.db_log(db, "INFO", "SCAN",
                       f"全量扫描开始：{len(target_groups)} 个课程组，共 {grand_total} 个视频")

    total_new = 0
    total_deleted = 0
    total_updated = 0
    total_scanned = 0
    all_errors = []
    processed = [0]  # 跨组累计

    def on_progress(current, total, thread_stats=None):
        """每视频进度回调（跨组累计）"""
        cumulative = processed[0] + current
        pct = int(cumulative / grand_total * 100) if grand_total > 0 else 0
        task.progress = pct
        task.scanned_files = cumulative
        task.message = f"正在处理 {cumulative}/{grand_total} 视频 ({pct}%)"
        if thread_stats:
            task.thread_progress = json.dumps(thread_stats)
        try:
            db.commit()
        except Exception:
            db.rollback()

    def on_phase(phase):
        """阶段切换回调"""
        task.scan_phase = phase
        try:
            db.commit()
        except Exception:
            db.rollback()

    for group in target_groups:
        try:
            result = course_group_service.scan_group_courses(db, group.id,
                                                              progress_callback=on_progress,
                                                              phase_callback=on_phase)
            total_new += result["new_chapters"]
            total_deleted += result.get("deleted_chapters", 0)
            total_updated += result.get("updated_chapters", 0)
            total_scanned += result["total_scanned"]
            processed[0] += result["total_scanned"]
            all_errors.extend(result.get("errors", []))
        except Exception as e:
            all_errors.append(f"课程组 [{group.name}] 扫描失败: {str(e)}")

    skipped_count = skipped_plugin
    task.status = "completed"
    task.progress = 100
    task.scanned_files = total_scanned
    task.new_added = total_new
    task.deleted = total_deleted
    task.updated = total_updated
    msg = f"全量扫描完成：{len(target_groups)} 个课程组"
    if skipped_count:
        msg += f"（跳过 {skipped_count} 个插件源课程组）"
    msg += f"，处理 {total_scanned} 个视频，新增 {total_new} 个章节"
    task.message = msg
    log_service.db_log(db, "INFO", "SCAN", msg)
    if all_errors:
        task.errors = "\n".join(all_errors[:50])
    task.completed_at = datetime.now(timezone.utc)
    db.commit()
