"""扫描服务"""
import os
import uuid
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session, joinedload
from app.models.course import Course
from app.schemas.course import ScanResult
from app.utils.file_utils import is_video_file, get_filename_without_ext
from app.utils.video_utils import get_video_metadata


# 常见视频文件夹路径
COMMON_VIDEO_PATHS = [
    # 容器/自定义环境变量（最高优先级，容器内一般是 /videos）
    lambda: os.environ.get("ISCHOOL_VIDEO_DIR", ""),
    # Windows 用户视频文件夹
    lambda: os.path.join(os.environ.get("USERPROFILE", ""), "Videos"),
    lambda: os.path.join(os.environ.get("USERPROFILE", ""), "视频"),
    # Windows 公共视频文件夹
    lambda: os.path.join(os.environ.get("PUBLIC", "C:\\Users\\Public"), "Videos"),
    lambda: os.path.join(os.environ.get("PUBLIC", "C:\\Users\\Public"), "视频"),
    # 常见的本地磁盘
    lambda: "D:\\Videos",
    lambda: "E:\\Videos",
    lambda: "F:\\Videos",
    lambda: "D:\\学习资料",
    lambda: "E:\\学习资料",
    # NAS 常见挂载路径 (飞牛OS)
    lambda: "/vol1/1000",
    lambda: "/vol1/2000",
    # Linux 常见挂载点
    lambda: "/videos",
    lambda: "/mnt/videos",
    lambda: "/media",
    # Windows 网络驱动器映射
    lambda: "Z:\\",
    lambda: "Y:\\",
]


def discover_video_folders() -> List[Tuple[str, str]]:
    """
    自动发现主机上的视频文件夹
    返回: [(路径, 描述), ...]
    """
    discovered = []

    for path_func in COMMON_VIDEO_PATHS:
        try:
            path = path_func()
            if path and os.path.exists(path) and os.path.isdir(path):
                # 检查是否包含视频文件
                has_videos = False
                try:
                    for root, dirs, files in os.walk(path):
                        for f in files:
                            if is_video_file(f):
                                has_videos = True
                                break
                        if has_videos:
                            break
                except PermissionError:
                    continue

                # 生成描述
                if "Videos" in path or "视频" in path:
                    desc = "系统视频文件夹"
                elif ":\\" in path and len(path) <= 3:
                    desc = f"本地磁盘 {path[0]}:"
                elif "/vol" in path:
                    desc = "NAS共享文件夹"
                elif len(path) == 2 and path[1] == ":":
                    desc = f"网络驱动器 {path[0]}:"
                else:
                    desc = os.path.basename(path) or path

                discovered.append((path, f"{desc} ({path})"))
        except Exception:
            continue

    return discovered


def scan_folder(db: Session, folder_path: Optional[str] = None) -> ScanResult:
    """
    扫描指定文件夹，识别视频文件并更新数据库
    支持统一编址路径 (如 /F/movies) 和传统路径
    """
    result = ScanResult()

    # 如果没有指定路径，从数据库配置获取
    if not folder_path:
        from app.models.system_config import SystemConfig
        config = db.query(SystemConfig).filter(
            SystemConfig.config_key == "video_folder_path"
        ).first()
        if config:
            folder_path = config.config_value
        else:
            # 尝试自动发现视频文件夹
            discovered = discover_video_folders()
            if discovered:
                folder_path = discovered[0][0]  # 使用第一个发现的路径
                result.errors.append(f"自动发现视频文件夹: {folder_path}")
            else:
                result.errors.append("未指定扫描路径且未发现视频文件夹")
                return result

    # 解析统一编址路径
    if folder_path.startswith("/"):
        from app.services.storage_service import resolve_alias_path
        resolved = resolve_alias_path(folder_path, db)
        if resolved:
            folder_path = resolved
        else:
            result.errors.append(f"无法解析统一编址路径: {folder_path}")
            return result

    # 验证文件夹路径
    if not os.path.exists(folder_path):
        result.errors.append(f"文件夹不存在: {folder_path}")
        return result

    if not os.path.isdir(folder_path):
        result.errors.append(f"路径不是文件夹: {folder_path}")
        return result

    # 收集所有视频文件路径
    video_files = set()
    try:
        for root, dirs, files in os.walk(folder_path):
            for filename in files:
                if is_video_file(filename):
                    file_path = os.path.join(root, filename)
                    video_files.add(file_path)
                    result.total_scanned += 1

                    try:
                        # 获取文件信息
                        file_stat = os.stat(file_path)
                        file_size = file_stat.st_size

                        # 从路径提取文件夹名称
                        rel_path = os.path.relpath(file_path, folder_path)
                        folder_name = os.path.dirname(rel_path).split(os.sep)[0] if os.path.dirname(rel_path) else None

                        # 查找或创建课程（不提交，避免关系同步问题）
                        course = db.query(Course).filter(Course.file_path == file_path).first()
                        is_new = False
                        if course:
                            course.file_size = file_size
                            is_new = False
                        else:
                            course = Course(
                                id=str(uuid.uuid4()),
                                name=get_filename_without_ext(filename),
                                file_path=file_path,
                                file_name=filename,
                                file_size=file_size,
                                folder_name=folder_name,
                                duration=0,
                                source_type="local"
                            )
                            db.add(course)
                            is_new = True

                        # 用实际 course_id 提取时长和缩略图
                        metadata = get_video_metadata(file_path, course.id)

                        # 更新时长和缩略图
                        course.duration = metadata["duration"]
                        if metadata["thumbnail_path"]:
                            course.thumbnail_path = metadata["thumbnail_path"]

                        if is_new:
                            result.new_added += 1
                        else:
                            result.updated += 1

                    except Exception as e:
                        result.errors.append(f"处理文件失败 {filename}: {str(e)}")

    except Exception as e:
        result.errors.append(f"扫描文件夹失败: {str(e)}")

    # 统一提交所有更改
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        result.errors.append(f"保存数据失败: {str(e)}")

    # 检查数据库中需要删除的记录（文件已不存在）
    all_courses = db.query(Course).options(
        joinedload(Course.progress)
    ).all()
    for c in all_courses:
        if c.file_path not in video_files:
            # 先删除关联进度，避免 NOT NULL 约束冲突
            if c.progress:
                db.delete(c.progress)
            db.delete(c)
            result.deleted += 1
    db.commit()

    return result


def count_video_files(folder_path: Optional[str] = None) -> int:
    """统计文件夹中的视频文件总数（不处理）"""
    if not folder_path:
        return 0

    if folder_path.startswith("/"):
        from app.services.storage_service import resolve_alias_path as _rap
        from app.core.database import SessionLocal
        _db = SessionLocal()
        try:
            resolved = _rap(folder_path, _db)
            if resolved:
                folder_path = resolved
        finally:
            _db.close()

    if not os.path.exists(folder_path) or not os.path.isdir(folder_path):
        return 0

    total = 0
    try:
        for root, dirs, files in os.walk(folder_path):
            for filename in files:
                if is_video_file(filename):
                    total += 1
    except Exception:
        pass
    return total


def scan_folder_with_progress(
    db: Session,
    folder_path: Optional[str] = None,
    progress_callback=None,
    total_files: int = 0,
) -> ScanResult:
    """带进度回调的文件夹扫描"""
    result = ScanResult()

    if not folder_path:
        from app.models.system_config import SystemConfig
        config = db.query(SystemConfig).filter(
            SystemConfig.config_key == "video_folder_path"
        ).first()
        if config:
            folder_path = config.config_value
        else:
            result.errors.append("未指定扫描路径")
            return result

    if folder_path.startswith("/"):
        from app.services.storage_service import resolve_alias_path
        resolved = resolve_alias_path(folder_path, db)
        if resolved:
            folder_path = resolved
        else:
            result.errors.append(f"无法解析统一编址路径: {folder_path}")
            return result

    if not os.path.exists(folder_path):
        result.errors.append(f"文件夹不存在: {folder_path}")
        return result
    if not os.path.isdir(folder_path):
        result.errors.append(f"路径不是文件夹: {folder_path}")
        return result

    video_files = set()
    processed = [0]

    try:
        for root, dirs, files in os.walk(folder_path):
            for filename in files:
                if is_video_file(filename):
                    file_path = os.path.join(root, filename)
                    video_files.add(file_path)
                    result.total_scanned += 1

                    try:
                        file_stat = os.stat(file_path)
                        file_size = file_stat.st_size

                        rel_path = os.path.relpath(file_path, folder_path)
                        folder_name = os.path.dirname(rel_path).split(os.sep)[0] if os.path.dirname(rel_path) else None

                        course = db.query(Course).filter(Course.file_path == file_path).first()
                        is_new = False
                        if course:
                            course.file_size = file_size
                        else:
                            course = Course(
                                id=str(uuid.uuid4()),
                                name=get_filename_without_ext(filename),
                                file_path=file_path,
                                file_name=filename,
                                file_size=file_size,
                                folder_name=folder_name,
                                duration=0,
                                source_type="local",
                            )
                            db.add(course)
                            is_new = True

                        metadata = get_video_metadata(file_path, course.id)
                        course.duration = metadata["duration"]
                        if metadata["thumbnail_path"]:
                            course.thumbnail_path = metadata["thumbnail_path"]

                        if is_new:
                            result.new_added += 1
                        else:
                            result.updated += 1

                    except Exception as e:
                        result.errors.append(f"处理文件失败 {filename}: {str(e)}")

                    processed[0] += 1
                    if progress_callback:
                        progress_callback(processed[0], total_files, f"正在处理 ({processed[0]}/{total_files}): {filename}")

    except Exception as e:
        result.errors.append(f"扫描文件夹失败: {str(e)}")

    try:
        db.commit()
    except Exception as e:
        db.rollback()
        result.errors.append(f"保存数据失败: {str(e)}")

    # 清理已不存在的课程记录
    all_courses = db.query(Course).options(
        joinedload(Course.progress)
    ).all()
    for c in all_courses:
        if c.file_path not in video_files:
            if c.progress:
                db.delete(c.progress)
            db.delete(c)
            result.deleted += 1
    db.commit()

    return result
