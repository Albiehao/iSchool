"""科目管理 API 路由"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import require_admin, get_current_user
from app.models.subject import Subject
from app.models.user import User
from app.schemas.subject import (
    SubjectCreate, SubjectUpdate, SubjectResponse, SubjectListResponse
)

router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/subjects", response_model=dict)
def list_subjects(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """获取科目列表"""
    items = db.query(Subject).order_by(Subject.sort_order, Subject.name).all()
    return {
        "code": 200,
        "data": {
            "items": [SubjectResponse.model_validate(s).model_dump() for s in items],
            "total": len(items)
        }
    }


@router.post("/subjects", response_model=dict)
def create_subject(
    data: SubjectCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """创建科目"""
    existing = db.query(Subject).filter(Subject.name == data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="科目已存在")
    subject = Subject(name=data.name, description=data.description, sort_order=data.sort_order)
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return {
        "code": 200,
        "message": "科目创建成功",
        "data": SubjectResponse.model_validate(subject).model_dump()
    }


@router.put("/subjects/{subject_id}", response_model=dict)
def update_subject(
    subject_id: str,
    data: SubjectUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """更新科目"""
    subject = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="科目不存在")
    if data.name is not None:
        existing = db.query(Subject).filter(Subject.name == data.name, Subject.id != subject_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="科目名称已存在")
        subject.name = data.name
    if data.description is not None:
        subject.description = data.description
    if data.sort_order is not None:
        subject.sort_order = data.sort_order
    db.commit()
    db.refresh(subject)
    return {
        "code": 200,
        "message": "科目更新成功",
        "data": SubjectResponse.model_validate(subject).model_dump()
    }


@router.delete("/subjects/{subject_id}", response_model=dict)
def delete_subject(
    subject_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """删除科目"""
    subject = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="科目不存在")
    # 检查是否有课程引用此科目
    from app.models.course import Course
    count = db.query(Course).filter(Course.subject_id == subject_id, Course.is_deleted == False).count()
    if count > 0:
        raise HTTPException(status_code=400, detail=f"该科目下还有 {count} 门课程，无法删除")
    db.delete(subject)
    db.commit()
    return {"code": 200, "message": "科目已删除"}
