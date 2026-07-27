"""插件系统 API 路由

- GET  /plugins                       列出可用插件（元数据，支持 ?category 筛选）
- CRUD /plugin-bindings               三方账号绑定的增删改查
- POST /plugin-bindings/{id}/test     测试登录
- POST /plugin-bindings/{id}/sync     同步课程目录
- POST /plugin-bindings/{id}/resolve  解析某课时的 m3u8 地址（可选返回 m3u 文本）
- POST /plugin-bindings/{id}/sync-study-data  同步统计数据（数据插件）
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_admin
from app.core.database import get_db
from app.models.user import User
from app.plugins import PluginCategory, PluginError, RemoteLesson
from app.schemas.plugin import (
    CatalogResponse,
    MediaResolveRequest,
    MediaResolveResponse,
    PluginBindingCreate,
    PluginBindingUpdate,
)
from app.services import plugin_service, study_sync_service

router = APIRouter(dependencies=[Depends(require_admin)])


# ── 插件元数据 ───────────────────────────────────────────────
@router.get("/plugins", response_model=dict)
def list_plugins(
    category: Optional[str] = Query(None, description="按分类筛选：course | data"),
):
    """列出已注册插件的元数据。

    不传 category 返回全部，传 course/data 只返回对应分类。
    """
    if category:
        try:
            cat = PluginCategory(category)
            items = plugin_service.list_available_plugins(category=cat)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"无效分类: {category}")
    else:
        items = plugin_service.list_available_plugins()
    return {"code": 200, "message": "success", "data": {"items": items, "total": len(items)}}


# ── 绑定 CRUD ────────────────────────────────────────────────
@router.get("/plugin-bindings", response_model=dict)
def list_bindings(db: Session = Depends(get_db)):
    items = plugin_service.list_bindings(db)
    data = [plugin_service.to_response_dict(b) for b in items]
    return {"code": 200, "message": "success", "data": {"items": data, "total": len(data)}}


@router.get("/plugin-bindings/{binding_id}", response_model=dict)
def get_binding(binding_id: str, db: Session = Depends(get_db)):
    binding = plugin_service.get_binding(db, binding_id)
    if not binding:
        raise HTTPException(status_code=404, detail="绑定不存在")
    return {"code": 200, "message": "success", "data": plugin_service.to_response_dict(binding)}


@router.post("/plugin-bindings", response_model=dict)
def create_binding(payload: PluginBindingCreate, db: Session = Depends(get_db)):
    try:
        binding = plugin_service.create_binding(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"code": 200, "message": "success", "data": plugin_service.to_response_dict(binding)}


@router.put("/plugin-bindings/{binding_id}", response_model=dict)
def update_binding(binding_id: str, payload: PluginBindingUpdate, db: Session = Depends(get_db)):
    binding = plugin_service.update_binding(db, binding_id, payload)
    if not binding:
        raise HTTPException(status_code=404, detail="绑定不存在")
    return {"code": 200, "message": "success", "data": plugin_service.to_response_dict(binding)}


@router.delete("/plugin-bindings/{binding_id}", response_model=dict)
def delete_binding(binding_id: str, db: Session = Depends(get_db)):
    ok = plugin_service.delete_binding(db, binding_id)
    if not ok:
        raise HTTPException(status_code=404, detail="绑定不存在")
    return {"code": 200, "message": "success", "data": {"deleted": True}}


# ── 操作 ─────────────────────────────────────────────────────
@router.post("/plugin-bindings/{binding_id}/test", response_model=dict)
def test_login(binding_id: str, db: Session = Depends(get_db)):
    binding = plugin_service.get_binding(db, binding_id)
    if not binding:
        raise HTTPException(status_code=404, detail="绑定不存在")
    ok, msg = plugin_service.test_login(db, binding)
    return {"code": 200 if ok else 500, "message": msg, "data": {"success": ok, "message": msg}}


@router.post("/plugin-bindings/{binding_id}/sync", response_model=dict)
def sync_catalog(binding_id: str, db: Session = Depends(get_db)):
    binding = plugin_service.get_binding(db, binding_id)
    if not binding:
        raise HTTPException(status_code=404, detail="绑定不存在")
    try:
        catalog = plugin_service.sync_catalog(db, binding)
    except PluginError as e:
        raise HTTPException(status_code=500, detail=str(e))
    data = CatalogResponse(
        binding_id=binding.id,
        course_count=len(catalog.courses),
        lesson_count=catalog.lesson_count,
        courses=[c.model_dump() for c in catalog.courses],
    )
    return {"code": 200, "message": "success", "data": data.model_dump()}


@router.post("/plugin-bindings/{binding_id}/resolve", response_model=dict)
def resolve_media(binding_id: str, payload: MediaResolveRequest, db: Session = Depends(get_db)):
    binding = plugin_service.get_binding(db, binding_id)
    if not binding:
        raise HTTPException(status_code=404, detail="绑定不存在")
    lesson = RemoteLesson(
        external_id=payload.external_id,
        title=payload.title or payload.external_id,
        media_ref=payload.media_ref,
    )
    try:
        media, playlist = plugin_service.resolve_media(
            db, binding, lesson, include_playlist=payload.include_playlist
        )
    except PluginError as e:
        return {"code": 500, "message": str(e), "data": None}
    data = MediaResolveResponse(
        kind=media.kind, url=media.url, headers=media.headers, playlist=playlist
    )
    return {"code": 200, "message": "success", "data": data.model_dump()}


@router.post("/plugin-bindings/{binding_id}/sync-study-data", response_model=dict)
def sync_study_data(
    binding_id: str,
    since: Optional[datetime] = Query(None, description="增量同步起点（ISO 格式）"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """触发数据插件的学习数据同步。

    插件从外部系统拉取学习记录并写入 iSchool 统计数据库（DailyActivity）。
    可选 since 参数用于增量同步（只拉取该时间之后的数据）。
    """
    binding = plugin_service.get_binding(db, binding_id)
    if not binding:
        raise HTTPException(status_code=404, detail="绑定不存在")

    try:
        result = study_sync_service.sync_study_data(
            db,
            binding,
            user_id=current_user.id,
            since=since,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PluginError as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"code": 200, "message": "同步完成", "data": result}
