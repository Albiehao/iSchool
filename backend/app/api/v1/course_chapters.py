"""课程章节和文件夹管理 API 路由"""
import os
import uuid
import threading
from typing import List
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db, SessionLocal
from app.core.auth import require_admin
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.models.course_folder import CourseFolder
from app.models.user import User
from app.schemas.course_chapter import (
    CourseChapterCreate, CourseChapterUpdate, CourseChapterResponse,
    CourseChapterListResponse
)
from app.schemas.course_folder import (
    CourseFolderCreate, CourseFolderUpdate, CourseFolderResponse,
    CourseFolderListResponse, BatchCourseFolderCreate
)
from app.utils.file_utils import is_video_file, get_filename_without_ext
from app.utils.video_utils import get_video_metadata
from app.services.storage_service import resolve_alias_path
from app.models.plugin_binding import PluginBinding

router = APIRouter(dependencies=[Depends(require_admin)])


def _scan_folder_for_chapters(db: Session, course_id: str, folder_id: str, real_path: str) -> List[str]:
    """扫描文件夹内的视频文件并创建 CourseChapter 记录"""
    errors = []
    sort_order = 0

    # 收集所有视频文件，按文件名排序
    video_files = []
    try:
        for root, dirs, files in os.walk(real_path):
            for filename in sorted(files):
                if is_video_file(filename):
                    video_files.append((root, filename))
    except Exception as e:
        errors.append(f"扫描文件夹失败: {str(e)}")
        return errors

    for root, filename in video_files:
        file_path = os.path.join(root, filename)
        try:
            file_stat = os.stat(file_path)
            chapter_name = get_filename_without_ext(filename)

            chapter = CourseChapter(
                id=str(uuid.uuid4()),
                course_id=course_id,
                folder_id=folder_id,
                name=chapter_name,
                file_path=file_path,
                file_name=filename,
                file_size=file_stat.st_size,
                duration=0,
                sort_order=sort_order
            )
            db.add(chapter)
            db.flush()

            # 异步获取视频元数据（时长+缩略图）
            metadata = get_video_metadata(file_path, chapter.id)
            chapter.duration = metadata["duration"]

            sort_order += 1
        except Exception as e:
            errors.append(f"处理文件失败 {filename}: {str(e)}")

    return errors


def _background_scan(course_id: str, folder_id: str, real_path: str):
    """后台线程：扫描文件夹内的视频文件并创建 CourseChapter 记录"""
    from app.core.database import SessionLocal
    db = SessionLocal()
    try:
        errors = _scan_folder_for_chapters(db, course_id, folder_id, real_path)
        db.commit()
        if errors:
            print(f"[background_scan] {len(errors)} errors: {errors[:3]}")
    except Exception as e:
        db.rollback()
        print(f"[background_scan] Error: {e}")
    finally:
        db.close()


def _background_plugin_thumbnails(course_id: str):
    """后台线程：为插件源章节生成缩略图（使用正确的媒体请求头）"""
    from app.core.database import SessionLocal
    from app.models.course_chapter import CourseChapter
    from app.models.plugin_binding import PluginBinding
    from app.utils.video_utils import generate_thumbnail_from_m3u8
    from app.services.plugin_service import resolve_media
    from app.services.video_service import _extract_m3u8_url
    from app.plugins import RemoteLesson
    import json
    db = SessionLocal()
    try:
        chapters = db.query(CourseChapter).filter(
            CourseChapter.course_id == course_id,
            CourseChapter.file_path.startswith("plugin:")
        ).all()
        for ch in chapters:
            try:
                ref_data = json.loads(ch.file_path[7:])
                binding = db.query(PluginBinding).filter(
                    PluginBinding.id == ref_data["binding_id"]
                ).first()
                if not binding:
                    continue
                lesson = RemoteLesson(
                    external_id=ref_data.get("lesson_id", ""),
                    title=ref_data.get("title", ""),
                    media_ref=ref_data.get("media_ref", {}),
                )
                media, m3u8_text = resolve_media(db, binding, lesson, include_playlist=True)
                m3u8_url = _extract_m3u8_url(m3u8_text, media.url)
                if m3u8_url:
                    generate_thumbnail_from_m3u8(m3u8_url, ch.id, headers=media.headers)
            except Exception as e:
                print(f"[thumbnails] chapter {ch.id[:8]} failed: {e}")
        print(f"[background_plugin_thumbnails] done for {len(chapters)} chapters")
    except Exception as e:
        print(f"[background_plugin_thumbnails] Error: {e}")
    finally:
        db.close()


def _add_plugin_source_chapters(
    db: Session, course_id: str, folder: CourseFolder, folder_path: str
) -> List[str]:
    """从插件源 catalog_cache 创建章节（支持讲次分组）。

    如果 catalog 中的课时带有 group_title（讲次名），则：
    - 删除传入的空父文件夹，为每个讲次创建独立的 CourseFolder
    - 章节创建在对应的讲次文件夹下
    否则兼容旧数据平铺创建。

    存储的 file_path 为 JSON 格式 ("plugin:" + JSON)，
    包含完整的 media_ref 供视频流播放使用。
    """
    import json
    errors = []

    parts = folder_path.lstrip("/").split("/", 1)
    if len(parts) < 2:
        return ["路径格式错误，需要 /alias/课程名称"]

    alias, course_name = parts[0], parts[1]

    binding = db.query(PluginBinding).filter(
        PluginBinding.is_enabled == True,
        (PluginBinding.display_name == alias) | (PluginBinding.plugin_key == alias),
    ).first()
    if not binding or not binding.catalog_cache:
        return [f"别名 '{alias}' 未找到或未同步"]

    try:
        catalog = json.loads(binding.catalog_cache)
        courses_data = catalog.get("courses") or []
    except (json.JSONDecodeError, TypeError, AttributeError):
        return ["插件目录缓存损坏"]

    # 精确匹配课程名称，退回到包含匹配
    course_data = None
    for c in courses_data:
        if c.get("title") == course_name:
            course_data = c
            break
    if not course_data:
        for c in courses_data:
            cname = c.get("title") or ""
            if course_name in cname or cname in course_name:
                course_data = c
                break
    if not course_data:
        return [f"课程 '{course_name}' 未在插件源中找到"]

    lessons = course_data.get("lessons") or []

    # ── 解析用户在插件目录树中选中的子路径 ──
    # folder_path 格式: /启航/课程标题/选中/子/路径
    # 从 folder_path 中提取选中子路径（课程标题之后的部分）
    course_title = course_data.get("title", "")
    selected_sub = ""
    if course_title and course_title in folder_path:
        idx = folder_path.index(course_title)
        selected_sub = folder_path[idx + len(course_title):].strip("/")
    selected_parts = selected_sub.split("/") if selected_sub else []

    def _is_under_selected(np_list):
        """判断 node_path 是否在用户选中的路径下"""
        return np_list[:len(selected_parts)] == selected_parts

    def _relative_path(np_list):
        """计算相对路径：去掉了选中路径的前缀"""
        return np_list[len(selected_parts):]

    # ── 内部辅助：创建单条章节 ──
    def _make_one(fid: str, le: dict, sort_order: int):
        ext_id = le.get("external_id", "")
        title = le.get("title") or ext_id or "未命名课时"
        dur = le.get("duration")
        mr = le.get("media_ref") or {}
        # 存储完整 JSON 引用，供视频流端解析后调 resolve_media
        ref_data = {
            "source": "plugin",
            "binding_id": str(binding.id),
            "lesson_id": ext_id,
            "title": title,
            "media_ref": mr,
        }
        plugin_ref = "plugin:" + json.dumps(ref_data, ensure_ascii=False)

        chapter = CourseChapter(
            id=str(uuid.uuid4()),
            course_id=course_id,
            folder_id=fid,
            name=title,
            file_path=plugin_ref,
            file_name=title,
            duration=dur or 0,
            file_size=0,
            sort_order=sort_order,
        )
        db.add(chapter)
        db.flush()

    # ── 判断是否有 node_path（多层嵌套）或 group_title（单层分组） ──
    has_node_path = any(
        (le.get("extra") or {}).get("node_path")
        for le in lessons
    )
    has_groups = any(
        ((le.get("extra") or {}).get("group_title") or "").strip()
        for le in lessons
    )

    if has_node_path:
        # 多层嵌套：只取选中路径下的课时，按相对路径分组
        db.delete(folder)
        db.flush()
        folders: dict = {}
        for le in lessons:
            np = (le.get("extra") or {}).get("node_path") or []
            if not _is_under_selected(np):
                continue  # 不在选中路径下，跳过
            relative = _relative_path(np)
            key = tuple(relative)
            folders.setdefault(key, []).append(le)
        folder_order = 0
        for rel_tuple in sorted(folders.keys(), key=lambda x: x):
            glessons = folders[rel_tuple]
            rel_list = list(rel_tuple)
            if rel_list:
                label = rel_list[-1]
                leaf_path = f"{folder_path}/{'/'.join(rel_list)}"
            else:
                # 相对路径为空 → 就是选中的文件夹本身
                label = selected_parts[-1] if selected_parts else "其他"
                leaf_path = folder_path
            sub = CourseFolder(
                course_id=course_id,
                folder_path=leaf_path,
                label=label,
                sort_order=folder_order,
            )
            db.add(sub)
            db.flush()
            for i, le in enumerate(glessons):
                _make_one(sub.id, le, i)
            folder_order += 1
    elif has_groups:
        # 单层分组：只取选中路径下的课时
        filtered = [le for le in lessons if _is_under_selected((le.get("extra") or {}).get("node_path") or [])]
        groups: dict = {}
        for le in filtered if filtered else lessons:
            g = ((le.get("extra") or {}).get("group_title") or "").strip()
            groups.setdefault(g, []).append(le)
        db.delete(folder)
        db.flush()
        folder_order = 0
        for gname in sorted(groups.keys(), key=lambda x: x.lower()):
            glessons = groups[gname]
            sub = CourseFolder(
                course_id=course_id,
                folder_path=f"{folder_path}/{gname}",
                label=gname or "其他",
                sort_order=folder_order,
            )
            db.add(sub)
            db.flush()
            for i, le in enumerate(glessons):
                _make_one(sub.id, le, i)
            folder_order += 1
    else:
        # 无分组 → 平铺到父文件夹（兼容旧数据）
        for i, le in enumerate(lessons):
            _make_one(folder.id, le, i)

    # ── 设置课程封面图 ──
    course = db.query(Course).filter(Course.id == course_id).first()
    if course and not course.cover_image:
        cover_url = course_data.get("cover_url") or ""
        if cover_url:
            course.cover_image = cover_url
            db.add(course)

    return errors


# ─── 章节管理 ─────────────────────────────────────────────

@router.get("/courses/{course_id}/chapters", response_model=dict)
def list_chapters(
    course_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """获取课程的章节列表"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    chapters = db.query(CourseChapter).filter(
        CourseChapter.course_id == course_id
    ).order_by(CourseChapter.sort_order, CourseChapter.created_at).all()
    return {
        "code": 200,
        "data": {
            "items": [CourseChapterResponse.model_validate(c).model_dump() for c in chapters],
            "total": len(chapters)
        }
    }


@router.post("/courses/{course_id}/chapters", response_model=dict)
def create_chapter(
    course_id: str,
    data: CourseChapterCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """创建章节"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    chapter = CourseChapter(
        course_id=course_id,
        folder_id=data.folder_id,
        name=data.name,
        file_path=data.file_path,
        file_name=data.file_name,
        duration=data.duration,
        file_size=data.file_size,
        sort_order=data.sort_order
    )
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    return {
        "code": 200,
        "message": "章节创建成功",
        "data": CourseChapterResponse.model_validate(chapter).model_dump()
    }


# ─── 章节排序 ──────────────────────────────────────────────

class ChapterOrderItem(BaseModel):
    id: str
    sort_order: int


class ReorderRequest(BaseModel):
    chapters: List[ChapterOrderItem]


@router.put("/courses/{course_id}/chapters/reorder", response_model=dict)
def reorder_chapters(
    course_id: str,
    data: ReorderRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """批量更新章节排序。"""
    updated = 0
    for item in data.chapters:
        chapter = db.query(CourseChapter).filter(
            CourseChapter.id == item.id,
            CourseChapter.course_id == course_id,
        ).first()
        if chapter:
            chapter.sort_order = item.sort_order
            updated += 1
    db.commit()
    return {"code": 200, "message": f"已更新 {updated} 个章节的排序", "data": {"updated": updated}}


@router.put("/courses/{course_id}/chapters/{chapter_id}", response_model=dict)
def update_chapter(
    course_id: str,
    chapter_id: str,
    data: CourseChapterUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """更新章节"""
    chapter = db.query(CourseChapter).filter(
        CourseChapter.id == chapter_id,
        CourseChapter.course_id == course_id
    ).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    if data.name is not None:
        chapter.name = data.name
    if data.file_path is not None:
        chapter.file_path = data.file_path
    if data.file_name is not None:
        chapter.file_name = data.file_name
    if data.duration is not None:
        chapter.duration = data.duration
    if data.file_size is not None:
        chapter.file_size = data.file_size
    if data.sort_order is not None:
        chapter.sort_order = data.sort_order
    db.commit()
    db.refresh(chapter)
    return {
        "code": 200,
        "message": "章节更新成功",
        "data": CourseChapterResponse.model_validate(chapter).model_dump()
    }


@router.delete("/courses/{course_id}/chapters/{chapter_id}", response_model=dict)
def delete_chapter(
    course_id: str,
    chapter_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """删除章节"""
    chapter = db.query(CourseChapter).filter(
        CourseChapter.id == chapter_id,
        CourseChapter.course_id == course_id
    ).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    db.delete(chapter)
    db.commit()
    return {"code": 200, "message": "章节已删除"}


# ─── 文件夹关联管理 ─────────────────────────────────────

@router.get("/courses/{course_id}/folders", response_model=dict)
def list_folders(
    course_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """获取课程关联的文件夹列表"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    folders = db.query(CourseFolder).filter(
        CourseFolder.course_id == course_id
    ).order_by(CourseFolder.sort_order).all()
    return {
        "code": 200,
        "data": {
            "items": [CourseFolderResponse.model_validate(f).model_dump() for f in folders],
            "total": len(folders)
        }
    }


@router.post("/courses/{course_id}/folders", response_model=dict)
def add_folder(
    course_id: str,
    data: CourseFolderCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """为课程添加文件夹关联（自动扫描文件夹内视频创建章节）"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    # 验证并解析文件夹路径
    real_path = data.folder_path
    is_plugin = False
    if real_path.startswith("/"):
        resolved = resolve_alias_path(real_path, db)
        if resolved:
            real_path = resolved
        else:
            # resolve_alias_path 返回 None → 可能是插件源虚拟路径
            is_plugin = True

    if not is_plugin and not os.path.exists(real_path):
        raise HTTPException(status_code=400, detail=f"文件夹不存在: {real_path}")
    if not is_plugin and not os.path.isdir(real_path):
        raise HTTPException(status_code=400, detail=f"路径不是文件夹: {real_path}")

    # 查重：同一课程下不允许重复的文件夹路径
    existing = db.query(CourseFolder).filter(
        CourseFolder.course_id == course_id,
        CourseFolder.folder_path == data.folder_path
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该文件夹已关联到此课程")

    folder = CourseFolder(
        course_id=course_id,
        folder_path=data.folder_path,
        label=data.label,
        sort_order=data.sort_order
    )
    db.add(folder)
    db.commit()
    db.refresh(folder)

    if is_plugin:
        # 插件源：从 catalog_cache 创章节（同步，无需后台扫描）
        plugin_errors = _add_plugin_source_chapters(db, course_id, folder, data.folder_path)
        db.commit()
        # (有分组时父 folder 会被删除) 统计整个课程的章节数
        chapter_count = db.query(CourseChapter).filter(
            CourseChapter.course_id == course_id
        ).count()
        msg = f"插件源文件夹已关联，已导入 {chapter_count} 个课时"
        if plugin_errors:
            msg += f"，{len(plugin_errors)} 个警告"
        # 后台生成插件源章节缩略图
        t = threading.Thread(
            target=_background_plugin_thumbnails,
            args=(course_id,),
            daemon=True,
        )
        t.start()
        return {
            "code": 200,
            "message": msg,
            "data": CourseFolderResponse.model_validate(folder).model_dump(),
        }

    # 后台异步扫描文件夹，不阻塞响应
    thread = threading.Thread(
        target=_background_scan,
        args=(course_id, folder.id, real_path),
        daemon=True
    )
    thread.start()

    return {
        "code": 200,
        "message": "文件夹已关联，正在后台扫描视频...",
        "data": CourseFolderResponse.model_validate(folder).model_dump(),
        "scan_pending": True
    }


@router.put("/courses/{course_id}/folders/{folder_id}", response_model=dict)
def update_folder(
    course_id: str,
    folder_id: str,
    data: CourseFolderUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """更新文件夹关联信息"""
    folder = db.query(CourseFolder).filter(
        CourseFolder.id == folder_id,
        CourseFolder.course_id == course_id
    ).first()
    if not folder:
        raise HTTPException(status_code=404, detail="文件夹关联不存在")
    if data.label is not None:
        folder.label = data.label
    if data.sort_order is not None:
        folder.sort_order = data.sort_order
    db.commit()
    db.refresh(folder)
    return {
        "code": 200,
        "message": "文件夹已更新",
        "data": CourseFolderResponse.model_validate(folder).model_dump()
    }


@router.delete("/courses/{course_id}/folders/{folder_id}", response_model=dict)
def remove_folder(
    course_id: str,
    folder_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """移除文件夹关联（同时删除文件夹下的章节）"""
    folder = db.query(CourseFolder).filter(
        CourseFolder.id == folder_id,
        CourseFolder.course_id == course_id
    ).first()
    if not folder:
        raise HTTPException(status_code=404, detail="文件夹关联不存在")

    try:
        # 先删除该文件夹下的所有章节
        chapters = db.query(CourseChapter).filter(
            CourseChapter.folder_id == folder_id
        ).all()
        chapter_count = len(chapters)
        for ch in chapters:
            db.delete(ch)

        folder_label = folder.label or folder.folder_path.rsplit("/", 1)[-1]
        db.delete(folder)
        db.commit()
        return {
            "code": 200,
            "message": f"文件夹「{folder_label}」已移除，{chapter_count} 个章节已同步删除"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"移除文件夹失败: {str(e)}")


@router.post("/courses/{course_id}/folders/batch", response_model=dict)
def add_folders_batch(
    course_id: str,
    data: BatchCourseFolderCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """批量添加文件夹"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    added = []
    errors = []
    has_plugin_folders = False

    for f in data.folders:
        real_path = f.folder_path
        is_plugin = False
        if real_path.startswith("/"):
            resolved = resolve_alias_path(real_path, db)
            if resolved:
                real_path = resolved
            else:
                is_plugin = True

        if not is_plugin and not os.path.isdir(real_path):
            errors.append(f"文件夹不存在: {real_path}")
            continue

        existing = db.query(CourseFolder).filter(
            CourseFolder.course_id == course_id,
            CourseFolder.folder_path == f.folder_path
        ).first()
        if existing:
            errors.append(f"文件夹已存在: {f.folder_path}")
            continue

        folder = CourseFolder(
            course_id=course_id,
            folder_path=f.folder_path,
            label=f.label,
            sort_order=f.sort_order
        )
        db.add(folder)
        db.flush()

        if is_plugin:
            has_plugin_folders = True
            # 插件源：从 catalog_cache 同步创建章节
            plugin_errors = _add_plugin_source_chapters(db, course_id, folder, f.folder_path)
            if plugin_errors:
                errors.extend(plugin_errors)
        else:
            thread = threading.Thread(
                target=_background_scan,
                args=(course_id, folder.id, real_path),
                daemon=True
            )
            thread.start()

        added.append(CourseFolderResponse.model_validate(folder).model_dump())

    db.commit()

    # 后台生成插件源章节缩略图
    if has_plugin_folders:
        t = threading.Thread(
            target=_background_plugin_thumbnails,
            args=(course_id,),
            daemon=True,
        )
        t.start()

    msg = f"成功添加 {len(added)} 个文件夹"
    if errors:
        msg += f"，{len(errors)} 个失败"

    return {
        "code": 200,
        "message": msg,
        "data": {
            "added": added,
            "errors": errors[:10]
        },
        "scan_pending": len(added) > 0
    }


# ─── 后台转码管理 ──────────────────────────────────────────

@router.post("/chapters/transcode", response_model=dict)
def batch_transcode(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """后台分批转码所有插件源章节视频（不阻塞接口响应）。"""
    from app.services.video_service import start_background_transcode

    chapters = db.query(CourseChapter).filter(
        CourseChapter.file_path.startswith("plugin:")
    ).all()

    started = 0
    already_cached = 0
    failed = 0

    for ch in chapters:
        result = start_background_transcode(ch)
        if result is True:
            already_cached += 1
        elif result is None:
            started += 1
        else:
            failed += 1

    return {
        "code": 200,
        "message": f"已启动 {started} 个后台转码，{already_cached} 个已缓存，{failed} 个失败",
        "data": {
            "started": started,
            "already_cached": already_cached,
            "failed": failed,
            "total": len(chapters),
        }
    }
