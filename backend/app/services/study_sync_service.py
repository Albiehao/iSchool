"""学习数据同步服务：供 DataPlugin 将外部学习记录接入 iSchool 统计系统

职责边界：
- 本模块是编排层，负责：复用插件会话 → 调用插件拉取数据 → 持久化到数据库
- 不处理「怎么登录/怎么拉取」，这些由具体 DataPlugin 实现
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core import crypto
from app.models.daily_activity import DailyActivity, DailySubjectActivity
from app.models.plugin_binding import PluginBinding
from app.models.subject import Subject
from app.plugins import (
    AuthSession,
    DataPlugin,
    ExternalStudyData,
    ExternalStudyRecord,
    PluginContext,
    PluginCredentials,
    PluginError,
    get_plugin,
)
from app.plugins.registry import get_plugin_class

logger = logging.getLogger("ischool.study_sync")


# ════════════════════════════════════════════════════════════════
#  内部辅助（复用 plugin_service 的模式）
# ════════════════════════════════════════════════════════════════


def _load_config(binding: PluginBinding) -> dict:
    import json

    if not binding.config_json:
        return {}
    try:
        return json.loads(binding.config_json)
    except json.JSONDecodeError:
        return {}


def _build_context(binding: PluginBinding, plugin: DataPlugin) -> PluginContext:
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
    except Exception:
        return None


def _save_session(db: Session, binding: PluginBinding, session: AuthSession) -> None:
    binding.session_cache = session.model_dump_json()
    binding.session_expires_at = session.expires_at
    db.add(binding)
    db.commit()


def _ensure_session(
    db: Session, binding: PluginBinding, plugin: DataPlugin, ctx: PluginContext
) -> AuthSession:
    """保证返回一个可用会话：优先复用缓存，失效则重新登录并回写缓存。"""
    cached = _load_cached_session(binding)
    if cached is not None:
        try:
            if plugin.validate_session(ctx, cached):
                ctx.apply_session(cached.cookies, cached.headers)
                return cached
        except PluginError:
            pass

    credentials = _build_credentials(binding)
    session = plugin.login(ctx, credentials)
    ctx.apply_session(session.cookies, session.headers)
    _save_session(db, binding, session)
    return session


# ════════════════════════════════════════════════════════════════
#  统计数据处理
# ════════════════════════════════════════════════════════════════


def process_study_records(
    db: Session,
    user_id: str,
    records: List[ExternalStudyRecord],
) -> Tuple[int, int]:
    """将外部学习记录持久化到 DailyActivity / DailySubjectActivity。

    Args:
        records: 外部学习记录列表

    Returns:
        (总处理记录数, 计入学科分布数)
    """
    subject_name_cache: dict[str, Optional[str]] = {}  # name -> id
    # 内存缓存已加载的 DailyActivity，避免同一天多条记录重复创建
    _activity_cache: dict[date, DailyActivity] = {}
    _subject_cache: dict[tuple[str, str, date], DailySubjectActivity] = {}  # (user_id, subject_id, date) -> obj

    subject_processed = 0

    for rec in records:
        # 1. 更新总学习时长（使用内存缓存避免 uncommitted 查询冲突）
        activity = _get_or_create_daily_activity(
            db, user_id, rec.study_date, _activity_cache
        )
        activity.minutes_watched += rec.minutes_watched
        db.add(activity)

        # 2. 更新学科分布（如果提供了学科名）
        if rec.subject_name:
            subject_id = _resolve_subject_id(db, rec.subject_name, subject_name_cache)
            if subject_id:
                cache_key = (user_id, subject_id, rec.study_date)
                subj_activity = _get_or_create_daily_subject_activity(
                    db, user_id, subject_id, rec.study_date, _subject_cache
                )
                subj_activity.minutes_watched += rec.minutes_watched
                db.add(subj_activity)
                subject_processed += 1

    db.commit()
    return len(records), subject_processed


def _get_or_create_daily_activity(
    db: Session,
    user_id: str,
    activity_date: date,
    cache: dict[date, DailyActivity],
) -> DailyActivity:
    if activity_date in cache:
        return cache[activity_date]
    existing = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.user_id == user_id,
            DailyActivity.date == activity_date,
        )
        .first()
    )
    if existing:
        cache[activity_date] = existing
        return existing
    import uuid

    obj = DailyActivity(
        id=str(uuid.uuid4()),
        user_id=user_id,
        date=activity_date,
        minutes_watched=0,
        courses_played=0,
    )
    cache[activity_date] = obj
    return obj


def _get_or_create_daily_subject_activity(
    db: Session,
    user_id: str,
    subject_id: str,
    activity_date: date,
    cache: dict[tuple[str, str, date], DailySubjectActivity],
) -> DailySubjectActivity:
    key = (user_id, subject_id, activity_date)
    if key in cache:
        return cache[key]
    existing = (
        db.query(DailySubjectActivity)
        .filter(
            DailySubjectActivity.user_id == user_id,
            DailySubjectActivity.subject_id == subject_id,
            DailySubjectActivity.date == activity_date,
        )
        .first()
    )
    if existing:
        cache[key] = existing
        return existing
    import uuid

    obj = DailySubjectActivity(
        id=str(uuid.uuid4()),
        user_id=user_id,
        subject_id=subject_id,
        date=activity_date,
        minutes_watched=0,
    )
    cache[key] = obj
    return obj


def _resolve_subject_id(
    db: Session, name: str, cache: dict[str, Optional[str]]
) -> Optional[str]:
    """通过学科名称查找 iSchool 中的学科 ID（带缓存）。"""
    if name in cache:
        return cache[name]

    subject = db.query(Subject).filter(Subject.name == name).first()
    subject_id = subject.id if subject else None
    cache[name] = subject_id
    if not subject_id:
        logger.warning("[study_sync] 未知学科名称: %s，跳过学科分布", name)
    return subject_id


# ════════════════════════════════════════════════════════════════
#  高层编排
# ════════════════════════════════════════════════════════════════


def sync_study_data(
    db: Session,
    binding: PluginBinding,
    user_id: str,
    since: Optional[datetime] = None,
) -> dict:
    """完整编排：复用会话 → 插件拉取学习记录 → 持久化。

    Args:
        binding: 插件绑定实例
        user_id: 学习记录归属的 iSchool 用户 ID
        since: 增量同步的时间起点

    Returns:
        同步结果统计

    Raises:
        PluginError: 插件执行失败时抛出
    """
    plugin: DataPlugin = get_plugin(binding.plugin_key)  # type: ignore[assignment]

    # 校验插件分类
    meta = get_plugin_class(binding.plugin_key).metadata
    if meta.category.value != "data":
        raise ValueError(f"插件 '{meta.key}' 不是数据插件 (category={meta.category.value})")

    with _build_context(binding, plugin) as ctx:
        try:
            plugin.setup(ctx)
            session = _ensure_session(db, binding, plugin, ctx)

            logger.info(
                "[study_sync] 开始同步: binding=%s, plugin=%s, since=%s",
                binding.id,
                meta.key,
                since,
            )

            # 调用插件拉取学习数据
            study_data: ExternalStudyData = plugin.sync_study_data(ctx, session, since=since)

            # 持久化
            total, subject_count = process_study_records(db, user_id, study_data.records)

            # 更新绑定同步时间
            now = datetime.now(timezone.utc)
            binding.last_sync_at = now
            db.add(binding)
            db.commit()

            result = {
                "binding_id": binding.id,
                "plugin_key": meta.key,
                "plugin_name": meta.name,
                "records_count": total,
                "subject_processed": subject_count,
                "source": study_data.source or meta.name,
                "data_date": str(study_data.data_date),
                "synced_at": now.isoformat(),
            }
            logger.info("[study_sync] 同步完成: %s", result)
            return result

        except PluginError:
            raise
        finally:
            plugin.teardown(ctx)


# ════════════════════════════════════════════════════════════════
#  单词背诵学习时长同步
# ════════════════════════════════════════════════════════════════


def _ensure_english_subject(db: Session) -> str:
    """获取"英语"学科 ID，不存在则创建。"""
    eng = db.query(Subject).filter(Subject.name == "英语").first()
    if eng:
        return eng.id
    import uuid

    eng = Subject(
        id=str(uuid.uuid4()),
        name="英语",
        description="英语学科（由单词背诵统计自动创建）",
    )
    db.add(eng)
    db.flush()
    return eng.id


def sync_vocab_to_activity(
    db: Session,
    user_id: str,
    target_date: date,
    minutes: int,
    prev_minutes: int = 0,
) -> None:
    """将单词背诵的学习时长同步到 DailyActivity / DailySubjectActivity。

    Args:
        user_id: 用户 ID
        target_date: 学习日期
        minutes: 新的学习分钟数
        prev_minutes: 之前的学习分钟数（用于计算增量）
    """
    delta = minutes - prev_minutes
    if delta == 0:
        return

    # 1. 更新总学习时长
    activity = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.user_id == user_id,
            DailyActivity.date == target_date,
        )
        .first()
    )
    if activity:
        activity.minutes_watched += delta
        db.add(activity)
    else:
        import uuid

        activity = DailyActivity(
            id=str(uuid.uuid4()),
            user_id=user_id,
            date=target_date,
            minutes_watched=max(0, delta),
            courses_played=0,
        )
        db.add(activity)

    # 2. 更新英语学科学习时长
    subject_id = _ensure_english_subject(db)
    subj = (
        db.query(DailySubjectActivity)
        .filter(
            DailySubjectActivity.user_id == user_id,
            DailySubjectActivity.subject_id == subject_id,
            DailySubjectActivity.date == target_date,
        )
        .first()
    )
    if subj:
        subj.minutes_watched += delta
        db.add(subj)
    else:
        import uuid

        subj = DailySubjectActivity(
            id=str(uuid.uuid4()),
            user_id=user_id,
            subject_id=subject_id,
            date=target_date,
            minutes_watched=max(0, delta),
        )
        db.add(subj)
