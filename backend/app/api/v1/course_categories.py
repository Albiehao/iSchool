"""课程分类管理 API 路由"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import require_admin
from app.models.course_category import CourseCategory
from app.models.user import User
from app.schemas.course_category import (
    CourseCategoryCreate, CourseCategoryUpdate, CourseCategoryResponse, CourseCategoryListResponse
)

router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/course-categories", response_model=dict)
def list_categories(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """获取课程分类列表"""
    items = db.query(CourseCategory).order_by(CourseCategory.sort_order, CourseCategory.name).all()
    return {
        "code": 200,
        "data": {
            "items": [CourseCategoryResponse.model_validate(c).model_dump() for c in items],
            "total": len(items)
        }
    }


@router.post("/course-categories", response_model=dict)
def create_category(
    data: CourseCategoryCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """创建课程分类"""
    existing = db.query(CourseCategory).filter(CourseCategory.name == data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="分类已存在")
    category = CourseCategory(name=data.name, description=data.description, sort_order=data.sort_order)
    db.add(category)
    db.commit()
    db.refresh(category)
    return {
        "code": 200,
        "message": "分类创建成功",
        "data": CourseCategoryResponse.model_validate(category).model_dump()
    }


@router.put("/course-categories/{category_id}", response_model=dict)
def update_category(
    category_id: str,
    data: CourseCategoryUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """更新课程分类"""
    category = db.query(CourseCategory).filter(CourseCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    if data.name is not None:
        existing = db.query(CourseCategory).filter(CourseCategory.name == data.name, CourseCategory.id != category_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="分类名称已存在")
        category.name = data.name
    if data.description is not None:
        category.description = data.description
    if data.sort_order is not None:
        category.sort_order = data.sort_order
    db.commit()
    db.refresh(category)
    return {
        "code": 200,
        "message": "分类更新成功",
        "data": CourseCategoryResponse.model_validate(category).model_dump()
    }


@router.delete("/course-categories/{category_id}", response_model=dict)
def delete_category(
    category_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """删除课程分类"""
    category = db.query(CourseCategory).filter(CourseCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    from app.models.course import Course
    count = db.query(Course).filter(Course.category_id == category_id, Course.is_deleted == False).count()
    if count > 0:
        raise HTTPException(status_code=400, detail=f"该分类下还有 {count} 门课程，无法删除")
    db.delete(category)
    db.commit()
    return {"code": 200, "message": "分类已删除"}
