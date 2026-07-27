"""系统日志服务"""
from datetime import datetime, timezone
from typing import Optional, Any
from sqlalchemy.orm import Session
from app.models.system_log import SystemLog
import uuid


def db_log(
    db: Session,
    level: str = "INFO",
    category: str = "SYSTEM",
    message: str = "",
    detail: Optional[Any] = None,
    user_id: Optional[str] = None,
) -> SystemLog:
    """写入一条系统日志"""
    log = SystemLog(
        id=str(uuid.uuid4()),
        level=level,
        category=category,
        message=message,
        detail=detail,
        user_id=user_id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(log)
    db.commit()
    return log


def get_logs(
    db: Session,
    page: int = 1,
    page_size: int = 50,
    level: Optional[str] = None,
    category: Optional[str] = None,
) -> tuple[list[SystemLog], int]:
    """查询日志（按时间倒序）"""
    q = db.query(SystemLog)
    if level:
        q = q.filter(SystemLog.level == level)
    if category:
        q = q.filter(SystemLog.category == category)

    total = q.count()
    items = (
        q.order_by(SystemLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def clear_logs(db: Session, before_days: int = 30) -> int:
    """清理指定天数之前的日志"""
    from datetime import timedelta
    cutoff = datetime.now(timezone.utc) - timedelta(days=before_days)
    deleted = db.query(SystemLog).filter(SystemLog.created_at < cutoff).delete()
    db.commit()
    return deleted


def get_log_categories(db: Session) -> list[str]:
    """获取所有日志分类"""
    from sqlalchemy import distinct
    rows = db.query(distinct(SystemLog.category)).all()
    return sorted([r[0] for r in rows if r[0]])


def get_log_levels(db: Session) -> list[str]:
    """获取所有日志级别"""
    from sqlalchemy import distinct
    rows = db.query(distinct(SystemLog.level)).all()
    return sorted([r[0] for r in rows if r[0]])
