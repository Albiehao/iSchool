"""存储统一编址工具 — 别名↔真实路径解析"""
import os
from typing import Optional
from sqlalchemy.orm import Session

from app.models.local_storage import LocalStorage
from app.models.plugin_binding import PluginBinding
from app.models.webdav_source import WebDAVSource

# 统一编址前缀
ALIAS_PREFIX = "/"


def resolve_alias_path(unified_path: str, db: Session) -> Optional[str]:
    """
    将统一编址路径 `/<alias>/sub/path` 解析为容器内真实路径。
    返回 None 表示别名未找到或已禁用。
    示例: /F/movies/数学 → /mnt/f/movies/数学
    """
    if not unified_path.startswith(ALIAS_PREFIX):
        return None

    parts = unified_path.lstrip(ALIAS_PREFIX).split("/", 1)
    alias = parts[0]
    sub_path = parts[1] if len(parts) > 1 else ""

    # 1. 查询本地存储
    local = db.query(LocalStorage).filter(
        LocalStorage.alias == alias,
        LocalStorage.is_enabled == True,
    ).first()
    if local:
        real = local.path
        if sub_path:
            real = os.path.join(real, sub_path)
        return os.path.normpath(real)

    # 2. 查询 WebDAV 源（用 name 作为别名）
    wdav = db.query(WebDAVSource).filter(
        WebDAVSource.name == alias,
        WebDAVSource.is_enabled == True,
    ).first()
    if wdav:
        # WebDAV 挂载点：ISCHOOL_VIDEO_DIR/<name>
        # is_mounted 是运行时状态，由 browse_folder 后续用 os.path.isdir 验证
        video_dir = os.environ.get("ISCHOOL_VIDEO_DIR", "/videos")
        real = os.path.join(video_dir, wdav.name)
        if sub_path:
            real = os.path.join(real, sub_path)
        return os.path.normpath(real)

    return None


def validate_unified_path(unified_path: str, db: Session) -> tuple[bool, str]:
    """
    验证统一编址路径是否合法，返回 (是否合法, 错误信息或解析后的真实路径)。
    格式要求: /<alias>/[...] 其中 alias 必须在 LocalStorage 或 WebDAV 中已注册且已启用。
    """
    if not unified_path.startswith(ALIAS_PREFIX):
        return False, "路径必须以 / 开头（统一编址格式）"

    parts = unified_path.lstrip(ALIAS_PREFIX).split("/", 1)
    alias = parts[0]
    if not alias:
        return False, "别名不能为空"

    resolved = resolve_alias_path(unified_path, db)
    if resolved is None:
        return False, f"别名 '{alias}' 未找到或已禁用"

    return True, resolved



def get_alias_for_real_path(real_path: str, db: Session) -> Optional[str]:
    """
    反查：给定容器内真实路径，返回统一编址路径。
    用于扫描时生成课程的统一编址文件夹路径。
    """
    real_path = os.path.normpath(real_path)

    # 1. 查本地存储
    local_sources = db.query(LocalStorage).filter(LocalStorage.is_enabled == True).all()
    for ls in local_sources:
        ls_path = os.path.normpath(ls.path)
        if real_path == ls_path or real_path.startswith(ls_path + os.sep):
            rel = os.path.relpath(real_path, ls_path)
            if rel == ".":
                return f"/{ls.alias}"
            return f"/{ls.alias}/{rel.replace(os.sep, '/')}"

    # 2. 查 WebDAV 挂载点
    video_dir = os.environ.get("ISCHOOL_VIDEO_DIR", "/videos")
    wdav_sources = db.query(WebDAVSource).filter(
        WebDAVSource.is_enabled == True,
    ).all()
    for wd in wdav_sources:
        wd_path = os.path.normpath(os.path.join(video_dir, wd.name))
        if real_path == wd_path or real_path.startswith(wd_path + os.sep):
            rel = os.path.relpath(real_path, wd_path)
            if rel == ".":
                return f"/{wd.name}"
            return f"/{wd.name}/{rel.replace(os.sep, '/')}"

    return None


def list_storage_sources(db: Session) -> list[dict]:
    """返回所有可用的存储源列表（统一编址格式）"""
    sources = []

    # 本地存储
    local_list = db.query(LocalStorage).filter(LocalStorage.is_enabled == True).all()
    for ls in local_list:
        mounted = os.path.isdir(ls.path)
        sources.append({
            "type": "local",
            "id": ls.id,
            "alias": ls.alias,
            "name": ls.description or ls.alias,
            "path": ls.path,
            "unified_path": f"/{ls.alias}",
            "is_mounted": mounted,
            "description": ls.description,
        })

    # 3. 插件源
    plugin_list = db.query(PluginBinding).filter(
        PluginBinding.is_enabled == True,
    ).all()
    for pb in plugin_list:
        alias = pb.display_name or pb.plugin_key
        has_catalog = bool(pb.catalog_cache)
        has_session = bool(pb.session_cache)
        sources.append({
            "type": "plugin",
            "id": pb.id,
            "alias": alias,
            "name": pb.display_name or pb.plugin_key,
            "path": f"/{alias}",
            "unified_path": f"/{alias}",
            "is_mounted": has_session and has_catalog,
            "plugin_key": pb.plugin_key,
            "has_catalog": has_catalog,
            "last_error": pb.last_error,
            "last_sync_at": pb.last_sync_at,
        })

    # WebDAV 源
    video_dir = os.environ.get("ISCHOOL_VIDEO_DIR", "/videos")
    wdav_list = db.query(WebDAVSource).filter(WebDAVSource.is_enabled == True).all()
    for wd in wdav_list:
        wd_real = os.path.join(video_dir, wd.name)
        # is_mounted 是运行时状态，通过目录是否存在来判断
        mounted = os.path.isdir(wd_real)
        sources.append({
            "type": "webdav",
            "id": wd.id,
            "alias": wd.name,
            "name": wd.display_name or wd.name,
            "path": wd_real,
            "unified_path": f"/{wd.name}",
            "is_mounted": mounted,
            "url": wd.url,
            "vendor": wd.vendor,
        })

    return sources
