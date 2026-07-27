"""系统日志 API"""
import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_optional_user, require_admin, decode_access_token
from app.models.user import User
from app.services import log_service
from app.services.log_stream import get_recent_logs, subscribe, unsubscribe

router = APIRouter()


@router.get("/logs", response_model=dict)
def list_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    level: str = Query(None),
    category: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """获取系统日志（仅管理员）"""
    items, total = log_service.get_logs(
        db, page=page, page_size=page_size,
        level=level, category=category,
    )
    return {
        "code": 200,
        "data": {
            "items": [
                {
                    "id": item.id,
                    "level": item.level,
                    "category": item.category,
                    "message": item.message,
                    "detail": item.detail,
                    "user_id": item.user_id,
                    "created_at": item.created_at.isoformat() if item.created_at else "",
                }
                for item in items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    }


@router.get("/logs/filters", response_model=dict)
def get_log_filters(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """获取可用的日志过滤选项"""
    categories = log_service.get_log_categories(db)
    levels = log_service.get_log_levels(db)
    return {
        "code": 200,
        "data": {
            "categories": categories,
            "levels": levels,
        }
    }


@router.get("/logs/debug/stream")
async def stream_debug_logs(
    token: str = Query(None),
    current_user: User = Depends(get_optional_user),
):
    """SSE 实时调试日志流（仅管理员）
    同时支持 Authorization header 和 query token（供 EventSource 使用）
    """
    # 如果 header 未提供，尝试从 query token 解析
    if not current_user and token:
        payload = decode_access_token(token)
        if payload:
            db = next(get_db())
            user = db.query(User).filter(User.id == payload.get("sub")).first()
            db.close()
            if user and user.is_active and user.role == "admin":
                current_user = user

    if not current_user or current_user.role != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    async def event_generator():
        queue = await subscribe()
        try:
            # 先推送最近的历史日志
            recent = get_recent_logs()
            if recent:
                yield f"data: {json.dumps({'type': 'history', 'logs': recent})}\n\n"

            # 持续推送新日志
            while True:
                try:
                    entry = await asyncio.wait_for(queue.get(), timeout=3)
                    yield f"data: {json.dumps({'type': 'log', 'entry': entry})}\n\n"
                except asyncio.TimeoutError:
                    # 发送心跳保持连接
                    yield ": heartbeat\n\n"
        finally:
            unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.delete("/logs", response_model=dict)
def delete_logs(
    before_days: int = Query(30, ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """清理指定天数之前的日志（仅管理员）"""
    deleted = log_service.clear_logs(db, before_days=before_days)
    return {"code": 200, "message": f"已清理 {deleted} 条日志"}
