"""WebDAV 源 API 路由"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.webdav_source import (
    WebDAVSourceCreate, WebDAVSourceUpdate,
    WebDAVSourceResponse, WebDAVSourceListResponse,
    WebDAVSourceTestPayload, WebDAVTestResult,
)
from app.services import webdav_service
from app.core.auth import require_admin


router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/webdav-sources", response_model=dict)
def list_webdav_sources(db: Session = Depends(get_db)):
    items = webdav_service.list_sources(db)
    data = [webdav_service.to_response_dict(s) for s in items]
    return {
        "code": 200,
        "message": "success",
        "data": {"items": data, "total": len(data)},
    }


@router.get("/webdav-sources/{source_id}", response_model=dict)
def get_webdav_source(source_id: str, db: Session = Depends(get_db)):
    src = webdav_service.get_source(db, source_id)
    if not src:
        raise HTTPException(status_code=404, detail="源不存在")
    return {"code": 200, "message": "success", "data": webdav_service.to_response_dict(src)}


@router.post("/webdav-sources", response_model=dict)
def create_webdav_source(payload: WebDAVSourceCreate, db: Session = Depends(get_db)):
    try:
        src = webdav_service.create_source(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    # 若启用则立即尝试挂载
    if src.is_enabled:
        ok, err = webdav_service.mount_source(src, wait_seconds=30)
        if not ok:
            src.last_mount_error = err
            db.add(src)
            db.commit()
            raise HTTPException(
                status_code=400,
                detail=f"源已创建但挂载失败: {err}",
            )
        else:
            if src.last_mount_error:
                src.last_mount_error = None
                db.add(src)
                db.commit()
    db.refresh(src)
    return {"code": 200, "message": "success", "data": webdav_service.to_response_dict(src)}


@router.put("/webdav-sources/{source_id}", response_model=dict)
def update_webdav_source(source_id: str, payload: WebDAVSourceUpdate, db: Session = Depends(get_db)):
    src = webdav_service.update_source(db, source_id, payload)
    if not src:
        raise HTTPException(status_code=404, detail="源不存在")
    # 关键字段变了 → 重新挂载
    changed = payload.model_dump(exclude_unset=True)
    remount_fields = {"url", "vendor", "username", "password", "read_only", "is_enabled"}
    if changed.keys() & remount_fields:
        # 先卸载
        webdav_service.unmount_source(src.id, name=src.name)
        # 启用则重新挂
        if src.is_enabled:
            ok, err = webdav_service.mount_source(src, wait_seconds=30)
            src.last_mount_error = None if ok else err
            db.add(src)
            db.commit()
            if not ok:
                raise HTTPException(
                    status_code=400,
                    detail=f"源已更新但重新挂载失败: {err}",
                )
    db.refresh(src)
    return {"code": 200, "message": "success", "data": webdav_service.to_response_dict(src)}


@router.delete("/webdav-sources/{source_id}", response_model=dict)
def delete_webdav_source(source_id: str, db: Session = Depends(get_db)):
    ok = webdav_service.delete_source(db, source_id)
    if not ok:
        raise HTTPException(status_code=404, detail="源不存在")
    return {"code": 200, "message": "success", "data": {"deleted": True}}


@router.post("/webdav-sources/{source_id}/mount", response_model=dict)
def mount_webdav_source(source_id: str, db: Session = Depends(get_db)):
    src = webdav_service.get_source(db, source_id)
    if not src:
        raise HTTPException(status_code=404, detail="源不存在")
    ok, err = webdav_service.mount_source(src, wait_seconds=30)
    src.last_mount_error = None if ok else err
    db.add(src)
    db.commit()
    db.refresh(src)
    if not ok:
        raise HTTPException(status_code=400, detail=err or "挂载失败")
    return {"code": 200, "message": "挂载成功", "data": webdav_service.to_response_dict(src)}


@router.post("/webdav-sources/{source_id}/unmount", response_model=dict)
def unmount_webdav_source(source_id: str, db: Session = Depends(get_db)):
    src = webdav_service.get_source(db, source_id)
    if not src:
        raise HTTPException(status_code=404, detail="源不存在")
    webdav_service.unmount_source(src.id, name=src.name)
    db.refresh(src)
    return {"code": 200, "message": "已卸载", "data": webdav_service.to_response_dict(src)}


@router.post("/webdav-sources/test", response_model=dict)
def test_webdav_connection(
    payload: WebDAVSourceTestPayload,
    db: Session = Depends(get_db),
):
    """测试连接；编辑已有源且密码留空时复用该源已保存的密码。"""
    pw_obs = None
    if payload.password:
        try:
            pw_obs = webdav_service.obscure_password(payload.password)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    elif payload.source_id:
        src = webdav_service.get_source(db, payload.source_id)
        if not src:
            raise HTTPException(status_code=404, detail="源不存在")
        pw_obs = src.password_obscured
    ok, msg, entries = webdav_service.test_connection(
        url=payload.url,
        vendor=payload.vendor or "other",
        username=payload.username,
        password_obscured=pw_obs,
    )
    result = WebDAVTestResult(success=ok, message=msg, entries=entries)
    return {"code": 200 if ok else 500, "message": msg, "data": result.model_dump()}
