"""插件服务：绑定 CRUD + 会话缓存 + 插件调用编排

职责边界：
- 本模块是「框架」，负责通用流程：加解密凭据、缓存/复用会话、按需重登、
  统一异常处理、把插件返回的数据契约转成 API 响应
- 具体「怎么登录/怎么抓/怎么解析」由各插件实现，本模块只按契约调用

核心编排：``_ensure_session`` 保证拿到一个可用会话（优先用缓存，过期则重登），
其上封装 ``sync_catalog`` / ``resolve_media`` 两个高层操作。
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core import crypto
from app.models.plugin_binding import PluginBinding
from app.plugins import (
    AuthSession,
    BasePlugin,
    CoursePlugin,
    MediaSource,
    PluginCategory,
    PluginContext,
    PluginCredentials,
    PluginError,
    RemoteCatalog,
    RemoteLesson,
    get_plugin,
    has_plugin,
    list_by_category,
    list_metadata,
)
from app.plugins.registry import get_plugin_class
from app.schemas.plugin import PluginBindingCreate, PluginBindingUpdate

logger = logging.getLogger("ischool.plugins")


# ============================================================
#  插件元数据
# ============================================================
def list_available_plugins(category: Optional[PluginCategory] = None) -> List[dict]:
    """列出已注册插件的元数据。

    Args:
        category: 可选，按分类筛选。不传则返回全部。
    """
    if category:
        return [m.model_dump() for m in list_by_category(category)]
    return [m.model_dump() for m in list_metadata()]


# ============================================================
#  绑定 CRUD
# ============================================================
def list_bindings(db: Session) -> List[PluginBinding]:
    return db.query(PluginBinding).order_by(PluginBinding.created_at.asc()).all()


def get_binding(db: Session, binding_id: str) -> Optional[PluginBinding]:
    return db.query(PluginBinding).filter(PluginBinding.id == binding_id).first()


def create_binding(db: Session, data: PluginBindingCreate) -> PluginBinding:
    if not has_plugin(data.plugin_key):
        raise ValueError(f"未知插件: {data.plugin_key}")
    binding = PluginBinding(
        plugin_key=data.plugin_key,
        display_name=data.display_name,
        base_url=data.base_url,
        username=data.username,
        password_encrypted=crypto.encrypt(data.password) if data.password else None,
        config_json=json.dumps(data.config or {}, ensure_ascii=False),
        is_enabled=data.is_enabled,
    )
    db.add(binding)
    db.commit()
    db.refresh(binding)
    return binding


def update_binding(
    db: Session, binding_id: str, data: PluginBindingUpdate
) -> Optional[PluginBinding]:
    binding = get_binding(db, binding_id)
    if not binding:
        return None
    payload = data.model_dump(exclude_unset=True)

    if "password" in payload:
        pw = payload.pop("password")
        if pw is None:
            pass  # 不修改
        elif pw == "":
            binding.password_encrypted = None
        else:
            binding.password_encrypted = crypto.encrypt(pw)

    if "config" in payload:
        cfg = payload.pop("config")
        binding.config_json = json.dumps(cfg or {}, ensure_ascii=False)

    for k, v in payload.items():
        setattr(binding, k, v)

    # 关键凭据变更 → 作废缓存会话
    if {"base_url", "username", "password", "config"} & set(
        data.model_dump(exclude_unset=True).keys()
    ):
        binding.session_cache = None
        binding.session_expires_at = None

    db.add(binding)
    db.commit()
    db.refresh(binding)
    return binding


def delete_binding(db: Session, binding_id: str) -> bool:
    binding = get_binding(db, binding_id)
    if not binding:
        return False
    db.delete(binding)
    db.commit()
    return True


# ============================================================
#  内部编排辅助
# ============================================================
def _load_config(binding: PluginBinding) -> dict:
    if not binding.config_json:
        return {}
    try:
        return json.loads(binding.config_json)
    except json.JSONDecodeError:
        return {}


def _build_context(binding: PluginBinding, plugin: CoursePlugin) -> PluginContext:
    base_url = binding.base_url or plugin.metadata.default_base_url
    return PluginContext(base_url=base_url, config=_load_config(binding), logger=logger)


def _build_credentials(binding: PluginBinding) -> PluginCredentials:
    return PluginCredentials(
        username=binding.username,
        password=crypto.decrypt(binding.password_encrypted) if binding.password_encrypted else None,
        base_url=binding.base_url,
        config=_load_config(binding),
    )


def _load_cached_session(binding: PluginBinding) -> Optional[AuthSession]:
    if not binding.session_cache:
        return None
    try:
        return AuthSession.model_validate_json(binding.session_cache)
    except Exception:  # noqa: BLE001 - 缓存损坏视为无会话
        return None


def _save_session(db: Session, binding: PluginBinding, session: AuthSession) -> None:
    binding.session_cache = session.model_dump_json()
    binding.session_expires_at = session.expires_at
    db.add(binding)
    db.commit()


def _ensure_session(
    db: Session, binding: PluginBinding, plugin: CoursePlugin, ctx: PluginContext
) -> AuthSession:
    """保证返回一个可用会话：优先复用缓存，失效则重新登录并回写缓存。"""
    cached = _load_cached_session(binding)
    if cached is not None:
        try:
            if plugin.validate_session(ctx, cached):
                ctx.apply_session(cached.cookies, cached.headers)
                return cached
        except PluginError:
            pass  # 校验失败 → 走重登

    credentials = _build_credentials(binding)
    session = plugin.login(ctx, credentials)
    ctx.apply_session(session.cookies, session.headers)
    _save_session(db, binding, session)
    return session


def _mark_error(db: Session, binding: PluginBinding, message: str) -> None:
    binding.last_error = message
    db.add(binding)
    db.commit()


def _clear_error(db: Session, binding: PluginBinding) -> None:
    if binding.last_error:
        binding.last_error = None
        db.add(binding)
        db.commit()


# ============================================================
#  高层操作
# ============================================================
def test_login(db: Session, binding: PluginBinding) -> Tuple[bool, str]:
    """强制走一次登录以验证凭据（不复用缓存）。"""
    plugin = get_plugin(binding.plugin_key)
    with _build_context(binding, plugin) as ctx:
        try:
            plugin.setup(ctx)
            credentials = _build_credentials(binding)
            session = plugin.login(ctx, credentials)
            _save_session(db, binding, session)
            _clear_error(db, binding)
            return True, "登录成功"
        except PluginError as e:
            _mark_error(db, binding, str(e))
            return False, str(e)
        except Exception as e:  # noqa: BLE001
            msg = f"登录异常: {e}"
            _mark_error(db, binding, msg)
            return False, msg
        finally:
            plugin.teardown(ctx)


def sync_catalog(db: Session, binding: PluginBinding) -> RemoteCatalog:
    """登录（复用会话）→ 拉取并解析课程目录。"""
    plugin = get_plugin(binding.plugin_key)
    with _build_context(binding, plugin) as ctx:
        try:
            plugin.setup(ctx)
            session = _ensure_session(db, binding, plugin, ctx)
            catalog = plugin.fetch_catalog(ctx, session)
            binding.catalog_cache = catalog.model_dump_json()
            binding.last_sync_at = datetime.now(timezone.utc)
            db.add(binding)
            db.commit()
            _clear_error(db, binding)
            return catalog
        except PluginError as e:
            _mark_error(db, binding, str(e))
            raise
        finally:
            plugin.teardown(ctx)


def resolve_media(
    db: Session,
    binding: PluginBinding,
    lesson: RemoteLesson,
    include_playlist: bool = False,
    config_override: Optional[dict] = None,
) -> Tuple[MediaSource, Optional[str]]:
    """解析单个课时 → 返回 (MediaSource, 可选的 m3u 文本)。

    Args:
        config_override: 临时覆盖插件配置（如临时切换清晰度），不影响持久化的绑定配置
    """
    plugin = get_plugin(binding.plugin_key)
    ctx = _build_context(binding, plugin)
    if config_override:
        ctx.config.update(config_override)
    # ── 手动管理生命周期 ──
    try:
        plugin.setup(ctx)
        session = _ensure_session(db, binding, plugin, ctx)
        media = plugin.resolve_media(ctx, session, lesson)
        playlist = None
        if include_playlist:
            playlist = plugin.fetch_playlist(ctx, media)
        _clear_error(db, binding)
        return media, playlist
    except PluginError as e:
        _mark_error(db, binding, str(e))
        raise
    finally:
        plugin.teardown(ctx)
        ctx.close()


# ============================================================
#  响应序列化
# ============================================================
def to_response_dict(binding: PluginBinding) -> dict:
    plugin_name = None
    logo_url = None
    try:
        meta = get_plugin_class(binding.plugin_key).metadata
        plugin_name = meta.name
        logo_url = meta.logo_url
    except PluginError:
        plugin_name = None
    return {
        "id": binding.id,
        "plugin_key": binding.plugin_key,
        "plugin_name": plugin_name,
        "logo_url": logo_url,
        "display_name": binding.display_name,
        "base_url": binding.base_url,
        "username": binding.username,
        "has_password": bool(binding.password_encrypted),
        "config": _load_config(binding),
        "is_enabled": bool(binding.is_enabled),
        "has_session": bool(binding.session_cache),
        "session_expires_at": binding.session_expires_at,
        "last_error": binding.last_error,
        "last_sync_at": binding.last_sync_at,
        "has_catalog": bool(binding.catalog_cache),
        "created_at": binding.created_at,
        "updated_at": binding.updated_at,
    }
