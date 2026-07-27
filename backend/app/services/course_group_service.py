# course_group_service.py - CourseGroup service
import os
import logging
import threading
from typing import Optional, List, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.course_group import CourseGroup
from app.models.course import Course
from app.models.course_folder import CourseFolder
from app.models.course_chapter import CourseChapter
from app.schemas.course_group import CourseGroupCreate, CourseGroupUpdate, CourseGroupResponse, CourseGroupListResponse
from app.utils.file_utils import is_video_file, get_filename_without_ext
from app.utils.video_utils import get_video_metadata, generate_thumbnail, get_video_duration
from app.services.storage_service import resolve_alias_path
from app.models.system_log import SystemLog


logger = logging.getLogger(__name__)


class _ProgressState:
    """扫描进度状态，用于回调传递"""
    def __init__(self):
        self.total_scanned = 0
        self.new_chapters = 0
        self.deleted_chapters = 0
        self.updated_chapters = 0
        self.errors = []


def get_course_groups(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    is_active: Optional[bool] = None
) -> CourseGroupListResponse:
    """获取课程组列表"""
    query = db.query(CourseGroup)

    # 搜索
    if search:
        query = query.filter(CourseGroup.name.contains(search))

    # 筛选启用状态
    if is_active is not None:
        query = query.filter(CourseGroup.is_active == is_active)

    # 总数
    total = query.count()

    # 分页
    items = query.order_by(CourseGroup.sort_order, CourseGroup.created_at.desc()) \
        .offset((page - 1) * page_size) \
        .limit(page_size) \
        .all()

    # 刷新每个课程组的实时统计数据（从章节表合计时长）
    for item in items:
        duration_sum = db.query(func.sum(CourseChapter.duration)).filter(
            CourseChapter.course_id.in_(
                db.query(Course.id).filter(Course.course_group_id == item.id)
            )
        ).scalar() or 0
        count = db.query(func.count(Course.id)).filter(
            Course.course_group_id == item.id,
            Course.is_deleted == False
        ).scalar() or 0
        item.course_count = count
        item.total_duration = round(float(duration_sum), 1)

        # 自动设置封面：取第一个有缩略图的课程的缩略图
        if not item.cover_image:
            first_course = db.query(Course).filter(
                Course.course_group_id == item.id,
                Course.is_deleted == False,
                Course.thumbnail_path.isnot(None)
            ).order_by(Course.sort_order).first()
            if first_course and first_course.thumbnail_path:
                item.cover_image = first_course.thumbnail_path

    db.commit()

    return CourseGroupListResponse(
        items=[CourseGroupResponse.model_validate(item) for item in items],
        total=total
    )


def get_course_group_by_id(db: Session, group_id: str) -> Optional[CourseGroup]:
    """根据ID获取课程组"""
    return db.query(CourseGroup).filter(CourseGroup.id == group_id).first()


def get_course_group_by_folder(db: Session, folder_path: str) -> Optional[CourseGroup]:
    """根据文件夹路径获取课程组"""
    return db.query(CourseGroup).filter(CourseGroup.folder_path == folder_path).first()


def create_course_group(db: Session, data: CourseGroupCreate, uploader_id: Optional[str] = None) -> CourseGroup:
    """创建课程组"""
    # 检查名称是否已存在
    existing = db.query(CourseGroup).filter(CourseGroup.name == data.name).first()
    if existing:
        raise ValueError(f"课程组名称 '{data.name}' 已存在")

    # 如果传了 folder_path，验证路径
    if data.folder_path:
        from app.services.storage_service import validate_unified_path

        # 检查文件夹路径是否已被使用
        existing_folder = db.query(CourseGroup).filter(CourseGroup.folder_path == data.folder_path).first()
        if existing_folder:
            raise ValueError(f"文件夹 '{data.folder_path}' 已被其他课程组使用")

        if not data.folder_path.startswith("/"):
            raise ValueError(
                f"文件夹路径必须使用统一编址格式（以 / 开头），如 /F/movies。"
                f"请先在「存储管理」中查看可用的存储源别名"
            )

        is_valid, resolved_or_error = validate_unified_path(data.folder_path, db)
        if not is_valid:
            raise ValueError(f"统一编址路径无效: {resolved_or_error}")

        if not os.path.exists(resolved_or_error):
            raise ValueError(
                f"文件夹 '{data.folder_path}' (解析为 '{resolved_or_error}') 不存在。"
                f"请确认 Docker volume 已正确挂载，且该目录下有内容"
            )

    group = CourseGroup(
        name=data.name,
        description=data.description,
        folder_path=data.folder_path,
        cover_image=data.cover_image,
        category_id=data.category_id,
        sort_order=data.sort_order,
        uploader_id=uploader_id
    )
    db.add(group)
    db.commit()
    db.refresh(group)
    return group


def update_course_group(db: Session, group_id: str, data: CourseGroupUpdate) -> Optional[CourseGroup]:
    """更新课程组"""
    group = get_course_group_by_id(db, group_id)
    if not group:
        return None

    # 检查名称是否已存在（排除当前记录）
    if data.name:
        existing = db.query(CourseGroup).filter(
            CourseGroup.name == data.name,
            CourseGroup.id != group_id
        ).first()
        if existing:
            raise ValueError(f"课程组名称 '{data.name}' 已存在")

    # 更新字段
    if data.name is not None:
        group.name = data.name
    if data.description is not None:
        group.description = data.description
    if data.sort_order is not None:
        group.sort_order = data.sort_order
    if data.is_active is not None:
        group.is_active = data.is_active
    if data.category_id is not None:
        group.category_id = data.category_id
    if data.cover_image is not None:
        group.cover_image = data.cover_image

    # 处理课程关联
    if data.course_ids is not None:
        # 解除不再关联的课程
        courses_to_unlink = db.query(Course).filter(
            Course.course_group_id == group_id,
            Course.is_deleted == False
        )
        if data.course_ids:
            courses_to_unlink = courses_to_unlink.filter(~Course.id.in_(data.course_ids))
        for c in courses_to_unlink.all():
            c.course_group_id = None

        # 关联新选择的课程
        if data.course_ids:
            db.query(Course).filter(
                Course.id.in_(data.course_ids),
                Course.is_deleted == False
            ).update({Course.course_group_id: group_id}, synchronize_session='fetch')

    db.commit()
    db.refresh(group)
    return group


def delete_course_group(db: Session, group_id: str, delete_courses: bool = False) -> bool:
    """删除课程组"""
    group = get_course_group_by_id(db, group_id)
    if not group:
        return False

    if delete_courses:
        # 删除关联的课程（含章节和文件夹）
        course_ids = [c.id for c in db.query(Course.id).filter(Course.course_group_id == group_id).all()]
        for cid in course_ids:
            db.query(CourseChapter).filter(CourseChapter.course_id == cid).delete()
            db.query(CourseFolder).filter(CourseFolder.course_id == cid).delete()
        db.query(Course).filter(Course.course_group_id == group_id).delete()
    else:
        # 取消关联，但不删除课程
        db.query(Course).filter(Course.course_group_id == group_id).update(
            {Course.course_group_id: None}
        )

    db.delete(group)
    db.commit()
    return True


def _count_group_videos(db: Session, group_id: str) -> int:
    """快速统计课程组下的视频总数（纯os.walk + is_video_file，不创建章节、不调ffmpeg）"""
    total = 0
    courses = db.query(Course).filter(
        Course.course_group_id == group_id,
        Course.is_deleted == False
    ).all()
    for course in courses:
        folders = db.query(CourseFolder).filter(
            CourseFolder.course_id == course.id
        ).all()
        for f in folders:
            raw = f.folder_path
            if not raw:
                continue
            real = resolve_alias_path(raw, db) or raw
            if not os.path.isdir(real):
                continue
            for root, dirs, files in os.walk(real):
                dirs[:] = [d for d in dirs if not d.startswith('.')]
                for fn in files:
                    if is_video_file(fn):
                        total += 1
    return total


def _scan_folder_walk(db, course, folder, result) -> list[dict]:
    """递归遍历文件夹，同步 CourseChapter（仅发现阶段，不含媒体处理）

    返回需要媒体处理的章节列表:
    [{"chapter_id", "file_path", "duration", "filename", "course_name"}, ...]
    """
    raw_path = folder.folder_path
    if not raw_path:
        return []

    # 统一编址路径 → 容器内真实路径
    resolved = resolve_alias_path(raw_path, db)
    folder_path = resolved or raw_path
    if not os.path.isdir(folder_path):
        if resolved is None and raw_path.startswith("/"):
            # 插件源虚拟路径，静默跳过
            logger.info("[扫描] 跳过插件源路径: %s", raw_path[:60])
        else:
            result["errors"].append(f"文件夹路径不可访问: {raw_path} (解析后: {folder_path})")
        return []

    logger.info("[扫描] 发现文件夹 [%s] -> %s", folder.label or raw_path[:50], folder_path[:80])

    # 当前文件夹已存在的章节
    existing = {
        ch.file_path: ch
        for ch in db.query(CourseChapter).filter(
            CourseChapter.folder_id == folder.id,
            CourseChapter.course_id == course.id
        ).all()
    }

    pending = []
    folder_videos = 0
    try:
        for root, dirs, files in os.walk(folder_path):
            dirs[:] = [d for d in dirs if not d.startswith('.')]

            for filename in sorted(files):
                if not is_video_file(filename):
                    continue

                file_path = os.path.join(root, filename)
                result["total_scanned"] += 1
                folder_videos += 1

                if file_path in existing:
                    ch = existing.pop(file_path)
                    result["updated_chapters"] += 1
                else:
                    name = get_filename_without_ext(filename)
                    file_size = os.path.getsize(file_path)
                    chapter = CourseChapter(
                        course_id=course.id,
                        folder_id=folder.id,
                        name=name,
                        file_path=file_path,
                        file_name=filename,
                        file_size=file_size,
                    )
                    db.add(chapter)
                    db.flush()
                    result["new_chapters"] += 1
                    ch = chapter

                # 收集到待处理队列
                pending.append({
                    "chapter_id": ch.id,
                    "file_path": ch.file_path,
                    "duration": ch.duration,
                    "filename": filename,
                    "course_name": course.name,
                })
    except Exception as e:
        result["errors"].append(f"文件夹 [{folder_path}] 扫描失败: {str(e)}")

    # 删除已不存在的章节
    deleted = 0
    for file_path, ch in existing.items():
        db.delete(ch)
        result["deleted_chapters"] += 1
        deleted += 1

    logger.info("[扫描] 文件夹完成: %d 视频, %d 新增, %d 更新, %d 删除",
                folder_videos, result["new_chapters"],
                result.get("updated_chapters", 0), deleted)

    return pending


def _process_media_parallel(pending: list, progress_callback=None) -> tuple[list, int]:
    """并行处理视频媒体（工作队列模式，12 线程从共享队列抢活）

    pending 中的所有视频放入共享队列，12 个线程抢活干，先干完的线程
    自动取下一个待处理视频，保证负载均衡。
    thread_stats = [{"id":0, "current":5, "total":20, "courses":"计网"}, ...]

    优化说明：
    - 每线程一次取 BATCH 个任务，减少锁竞争
    - 进度回调在锁外执行（回调内含 db.commit 不阻塞其他线程）
    - 进度快照在锁内复制，确保数据一致性
    """
    from app.core.database import SessionLocal

    total = len(pending)
    if total == 0:
        return [], 0

    MAX_WORKERS = 12
    BATCH_SIZE = 5  # 每线程一次取 5 个任务，减少锁竞争

    # 固定槽位信息（前端展示用）
    slot_info = [{"id": i, "current": 0, "total": 0, "courses": ""} for i in range(MAX_WORKERS)]

    logger.info("[扫描] ════════════════════════════════════════")
    logger.info("[扫描] 并行媒体处理: %d 个视频 (%d 线程，工作队列模式, batch=%d)", total, MAX_WORKERS, BATCH_SIZE)
    logger.info("[扫描] ════════════════════════════════════════")

    completed = [0]
    progress_lock = threading.Lock()
    all_errors = []
    errors_lock = threading.Lock()

    # 共享工作队列索引
    next_idx = [0]

    def worker(slot_id):
        """工作线程：从共享队列取任务处理，独立 DB 会话"""
        session = SessionLocal()
        try:
            while True:
                # 取一批任务（减少锁竞争）
                batch = []
                with progress_lock:
                    remaining = total - next_idx[0]
                    if remaining <= 0:
                        break
                    take = min(BATCH_SIZE, remaining)
                    for _ in range(take):
                        idx = next_idx[0]
                        next_idx[0] += 1
                        batch.append(pending[idx])
                    slot_info[slot_id]["total"] += take

                for item in batch:
                    ch = session.query(CourseChapter).filter(
                        CourseChapter.id == item["chapter_id"]
                    ).first()
                    if not ch:
                        with progress_lock:
                            slot_info[slot_id]["current"] += 1
                            completed[0] += 1
                        continue

                    cid = item["chapter_id"]
                    fp = item["file_path"]
                    fname = item["filename"]
                    cname = item.get("course_name", "?")[:16]

                    with progress_lock:
                        slot_info[slot_id]["current"] += 1
                        completed[0] += 1
                        current_global = completed[0]
                        slot_info[slot_id]["courses"] = cname[:16]
                        current_slot_info = list(slot_info)  # 锁内快照，确保一致性

                    logger.info("[扫描] [%d/%d] [线程%d/%s] %s",
                                current_global, total, slot_id, cname[:10], fname[:40])

                    # 1) 提取时长
                    if ch.duration == 0:
                        try:
                            dur = get_video_duration(fp)
                            if dur > 0:
                                ch.duration = dur
                            logger.info("[扫描]   [%d/%d] 时长: %.1fs %s", current_global, total, dur, "OK" if dur > 0 else "0s")
                        except Exception as e:
                            logger.warning("[扫描]   [%d/%d] 时长提取失败: %s", current_global, total, str(e)[:80])

                    # 2) 缩略图
                    try:
                        r = generate_thumbnail(fp, cid, seek_seconds=5)
                        logger.info("[扫描]   [%d/%d] 缩略图: %s", current_global, total, "OK" if r else "FAIL")
                    except Exception as e:
                        logger.warning("[扫描]   [%d/%d] 缩略图异常: %s", current_global, total, str(e)[:80])

                    session.commit()

                    # 进度回调在锁外执行（不阻塞其他工作线程）
                    if progress_callback:
                        progress_callback(current_global, total, current_slot_info)

        except Exception as e:
            try:
                session.rollback()
            except Exception:
                pass
            with errors_lock:
                all_errors.append(f"[线程{slot_id}/{fname}]{str(e)[:100]}")
        finally:
            session.close()

    # 启动线程池
    threads = []
    for i in range(MAX_WORKERS):
        t = threading.Thread(target=worker, args=(i,))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    # 最终回调
    if progress_callback:
        progress_callback(completed[0], total, list(slot_info))

    logger.info("[扫描] ════════════════════════════════════════")
    logger.info("[扫描] 并行媒体处理完成: %d/%d", completed[0], total)
    for si in slot_info:
        if si["total"] > 0:
            logger.info("[扫描]   线程 %d: %d/%d", si["id"], si["current"], si["total"])
    logger.info("[扫描] ════════════════════════════════════════")
    if all_errors:
        logger.warning("[扫描] 处理异常: %d 个", len(all_errors))
    return all_errors, completed[0]


def scan_course_folders(db: Session, course: Course) -> dict:
    """扫描单门课程的所有视频文件夹，同步课程章节

    遍历 CourseFolder 关联的文件夹路径，在 CourseChapter 表中
    增/删/改视频章节记录。

    兼容旧式课程：若没有 CourseFolder 但 course.file_path
    指向一个目录，则自动创建 CourseFolder 后扫描。
    """
    result = {
        "total_scanned": 0,
        "new_chapters": 0,
        "deleted_chapters": 0,
        "updated_chapters": 0,
        "errors": [],
    }

    folders = list(db.query(CourseFolder).filter(
        CourseFolder.course_id == course.id
    ).all())

    # 兼容旧式课程：没有 CourseFolder 但有 file_path 指向目录
    if not folders:
        if course.file_path and os.path.isdir(course.file_path):
            folder = CourseFolder(
                course_id=course.id,
                folder_path=course.file_path,
                label=course.name,
            )
            db.add(folder)
            db.flush()
            folders = [folder]
        elif course.file_path and os.path.isfile(course.file_path):
            # 单文件旧式课程：为其创建默认文件夹和章节
            folder = CourseFolder(
                course_id=course.id,
                folder_path=os.path.dirname(course.file_path),
                label=course.name,
            )
            db.add(folder)
            db.flush()
            # 为该文件创建章节
            file_stat = os.stat(course.file_path)
            name = get_filename_without_ext(course.file_name or os.path.basename(course.file_path))
            chapter = CourseChapter(
                course_id=course.id,
                folder_id=folder.id,
                name=name,
                file_path=course.file_path,
                file_name=course.file_name or os.path.basename(course.file_path),
                duration=course.duration or 0,
                file_size=course.file_size or file_stat.st_size,
            )
            db.add(chapter)
            db.flush()
            result["new_chapters"] += 1
            result["total_scanned"] += 1
            folders = [folder]
        else:
            result["errors"].append(
                f"课程 [{course.name}] 没有关联文件夹，请在课程编辑中添加文件夹路径"
            )
            return result

    for folder in folders:
        _scan_folder_walk(db, course, folder, result)

    return result


def scan_group_courses(db: Session, group_id: str,
                        progress_callback=None,
                        phase_callback=None) -> dict:
    """扫描课程组——先发现章节（单线程），再并行处理媒体（多线程）

    progress_callback: 每视频回调 callback(current, total, thread_stats=None)
    phase_callback: 阶段切换回调 callback(phase) — discovery / media / done
    """
    group = get_course_group_by_id(db, group_id)
    if not group:
        raise ValueError("课程组不存在")

    if phase_callback:
        phase_callback("discovery")

    result = {
        "total_scanned": 0,
        "total_videos": 0,
        "new_courses": 0,
        "deleted_courses": 0,
        "new_chapters": 0,
        "deleted_chapters": 0,
        "updated_chapters": 0,
        "errors": [],
    }

    courses = db.query(Course).filter(
        Course.course_group_id == group_id,
        Course.is_deleted == False
    ).all()

    if not courses:
        result["errors"].append("课程组下没有课程，无需扫描")
        return result

    logger.info("[扫描] ════════════════════════════════════════")
    logger.info("[扫描] 开始扫描 [%s]", group.name)
    logger.info("[扫描] 课程: %d", len(courses))
    logger.info("[扫描] ════════════════════════════════════════")

    # ── Phase 1: 发现章节（单线程，快速遍历文件夹） ──
    all_pending = []

    for course in courses:
        logger.info("[扫描] ── [%s] ──", course.name)
        # 写入持久化日志
        try:
            log_entry = SystemLog(level="INFO", category="SCAN",
                                  message=f"开始扫描课程 [{course.name}]（课程组: {group.name}）")
            db.add(log_entry)
            db.flush()
        except Exception:
            pass
        try:
            # 获取课程的所有文件夹
            folders = list(db.query(CourseFolder).filter(
                CourseFolder.course_id == course.id
            ).all())

            # 兼容旧式课程：没有 CourseFolder 但有 file_path
            if not folders:
                if course.file_path and os.path.isdir(course.file_path):
                    folder = CourseFolder(
                        course_id=course.id,
                        folder_path=course.file_path,
                        label=course.name,
                    )
                    db.add(folder)
                    db.flush()
                    folders = [folder]
                elif course.file_path and os.path.isfile(course.file_path):
                    folder = CourseFolder(
                        course_id=course.id,
                        folder_path=os.path.dirname(course.file_path),
                        label=course.name,
                    )
                    db.add(folder)
                    db.flush()
                    file_stat = os.stat(course.file_path)
                    name = get_filename_without_ext(course.file_name or os.path.basename(course.file_path))
                    chapter = CourseChapter(
                        course_id=course.id,
                        folder_id=folder.id,
                        name=name,
                        file_path=course.file_path,
                        file_name=course.file_name or os.path.basename(course.file_path),
                        duration=course.duration or 0,
                        file_size=course.file_size or file_stat.st_size,
                    )
                    db.add(chapter)
                    db.flush()
                    result["new_chapters"] += 1
                    result["total_scanned"] += 1
                    folders = [folder]
                else:
                    result["errors"].append(
                        f"课程 [{course.name}] 没有关联文件夹，请在课程编辑中添加文件夹路径"
                    )
                    continue

            for folder in folders:
                pending = _scan_folder_walk(db, course, folder, result)
                all_pending.extend(pending)
        except Exception as e:
            logger.error("课程 [%s] 扫描失败: %s", course.name, str(e))
            result["errors"].append(f"课程 [{course.name}] 扫描失败: {str(e)}")

    result["total_videos"] = len(all_pending)

    if phase_callback:
        phase_callback("media")

    # 先提交章节变更，让并行处理阶段能看到最新数据
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        result["errors"].append(f"保存章节数据失败: {str(e)}")
        return result

    # ── Phase 2: 并行媒体处理（多线程） ──
    if all_pending:
        media_errors, media_done = _process_media_parallel(all_pending, progress_callback)
        result["errors"].extend(media_errors)

    if phase_callback:
        phase_callback("done")

    # 更新课程组统计
    update_group_stats(db, group_id)

    # 课程组扫描完成日志
    logger.info("[扫描] ════════════════════════════════════════")
    logger.info("[扫描] [%s] 扫描完成", group.name)
    logger.info("[扫描]   新增章节: %d", result["new_chapters"])
    logger.info("[扫描]   更新章节: %d", result["updated_chapters"])
    logger.info("[扫描]   删除章节: %d", result["deleted_chapters"])
    logger.info("[扫描]   发现视频: %d", result["total_scanned"])
    logger.info("[扫描] ════════════════════════════════════════")
    try:
        log_entry = SystemLog(level="INFO", category="SCAN",
                              message=f"课程组 [{group.name}] 扫描完成：新增 {result['new_chapters']}，"
                                      f"更新 {result['updated_chapters']}，删除 {result['deleted_chapters']}，"
                                      f"发现 {result['total_scanned']} 个视频")
        db.add(log_entry)
        db.commit()
    except Exception:
        pass

    return result


def update_group_stats(db: Session, group_id: str):
    """更新课程组统计数据（course_count + chapter总时长）"""
    group = get_course_group_by_id(db, group_id)
    if not group:
        return

    # 统计课程数量
    count = db.query(func.count(Course.id)).filter(
        Course.course_group_id == group_id,
        Course.is_deleted == False
    ).scalar() or 0

    # 统计所有章节的总时长
    duration_sum = db.query(func.sum(CourseChapter.duration)).filter(
        CourseChapter.course_id.in_(
            db.query(Course.id).filter(
                Course.course_group_id == group_id,
                Course.is_deleted == False
            )
        )
    ).scalar() or 0

    group.course_count = count
    group.total_duration = round(float(duration_sum), 1)

    # 自动设置封面：取第一个有缩略图的课程的缩略图
    if not group.cover_image:
        first_course = db.query(Course).filter(
            Course.course_group_id == group_id,
            Course.is_deleted == False,
            Course.thumbnail_path.isnot(None)
        ).order_by(Course.sort_order).first()
        if first_course and first_course.thumbnail_path:
            group.cover_image = first_course.thumbnail_path

    db.commit()


def get_course_folders(db: Session, course_id: str) -> list[dict]:
    """获取课程下的文件夹列表（含章节数）"""
    folders = db.query(CourseFolder).filter(
        CourseFolder.course_id == course_id
    ).order_by(CourseFolder.sort_order).all()

    result = []
    for f in folders:
        chapter_count = db.query(func.count(CourseChapter.id)).filter(
            CourseChapter.folder_id == f.id
        ).scalar() or 0
        result.append({
            "id": f.id,
            "label": f.label or os.path.basename(f.folder_path),
            "folder_path": f.folder_path,
            "chapter_count": chapter_count,
            "sort_order": f.sort_order,
        })
    return result
