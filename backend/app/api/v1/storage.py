"""存储源管理 API 路由 — 统一编址管理"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import require_admin
from app.models.local_storage import LocalStorage
from app.schemas.local_storage import LocalStorageCreate, LocalStorageUpdate, LocalStorageResponse
from app.services.storage_service import list_storage_sources

router = APIRouter(tags=["存储管理"], dependencies=[Depends(require_admin)])


@router.get("/storage-sources")
def get_storage_sources(db: Session = Depends(get_db)):
    """获取所有存储源（本地 + WebDAV），按统一编址返回"""
    sources = list_storage_sources(db)
    return {"code": 200, "data": sources}


# ── 本地存储 CRUD ─────────────────────────────────


@router.get("/local-storage", response_model=list[LocalStorageResponse])
def list_local_storage(db: Session = Depends(get_db)):
    """列出所有本地存储"""
    items = db.query(LocalStorage).order_by(LocalStorage.alias).all()
    return [LocalStorageResponse.model_validate(item) for item in items]


@router.post("/local-storage", response_model=LocalStorageResponse, status_code=status.HTTP_201_CREATED)
def create_local_storage(data: LocalStorageCreate, db: Session = Depends(get_db)):
    """新增本地存储"""
    existing = db.query(LocalStorage).filter(
        (LocalStorage.alias == data.alias) | (LocalStorage.path == data.path)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"别名或路径已存在 (alias={existing.alias}, path={existing.path})"
        )
    item = LocalStorage(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return LocalStorageResponse.model_validate(item)


@router.put("/local-storage/{item_id}", response_model=LocalStorageResponse)
def update_local_storage(item_id: str, data: LocalStorageUpdate, db: Session = Depends(get_db)):
    """编辑本地存储"""
    item = db.query(LocalStorage).filter(LocalStorage.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在")
    update_data = data.model_dump(exclude_unset=True)
    if "alias" in update_data:
        conflict = db.query(LocalStorage).filter(
            LocalStorage.alias == update_data["alias"],
            LocalStorage.id != item_id,
        ).first()
        if conflict:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="别名已被占用")
    for key, val in update_data.items():
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return LocalStorageResponse.model_validate(item)


@router.delete("/local-storage/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_local_storage(item_id: str, db: Session = Depends(get_db)):
    """删除本地存储"""
    item = db.query(LocalStorage).filter(LocalStorage.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在")
    db.delete(item)
    db.commit()
