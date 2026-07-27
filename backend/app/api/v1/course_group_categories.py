"""课程组分类 API 路由"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.core.database import get_db
from app.core.auth import require_admin
from app.models.course_group_category import CourseGroupCategory
from app.models.user import User
from pydantic import BaseModel, Field
from datetime import datetime


router = APIRouter(dependencies=[Depends(require_admin)])


# ─── Schemas ────────────────

class CategoryResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    sort_order: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    sort_order: int = Field(0, ge=0)


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    sort_order: Optional[int] = Field(None, ge=0)


# ─── Routes ─────────────────

@router.get("/course-group-categories", response_model=dict)
def list_categories(
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """获取课程组分类列表"""
    query = db.query(CourseGroupCategory).order_by(CourseGroupCategory.sort_order, CourseGroupCategory.name)
    if search:
        query = query.filter(CourseGroupCategory.name.ilike(f"%{search}%"))
    categories = query.all()
    return {
        "code": 200,
        "data": {
            "items": [CategoryResponse.model_validate(c).model_dump() for c in categories],
            "total": len(categories)
        }
    }


@router.get("/course-group-categories/{category_id}", response_model=dict)
def get_category(
    category_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """获取课程组分类详情"""
    cat = db.query(CourseGroupCategory).filter(CourseGroupCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="分类不存在")
    return {
        "code": 200,
        "data": CategoryResponse.model_validate(cat).model_dump()
    }


@router.post("/course-group-categories", response_model=dict)
def create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """创建课程组分类"""
    existing = db.query(CourseGroupCategory).filter(CourseGroupCategory.name == data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="分类名称已存在")
    cat = CourseGroupCategory(name=data.name, description=data.description, sort_order=data.sort_order)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return {
        "code": 200,
        "message": "分类创建成功",
        "data": CategoryResponse.model_validate(cat).model_dump()
    }


@router.put("/course-group-categories/{category_id}", response_model=dict)
def update_category(
    category_id: str,
    data: CategoryUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """更新课程组分类"""
    cat = db.query(CourseGroupCategory).filter(CourseGroupCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="分类不存在")
    if data.name is not None:
        existing = db.query(CourseGroupCategory).filter(
            CourseGroupCategory.name == data.name,
            CourseGroupCategory.id != category_id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="分类名称已存在")
        cat.name = data.name
    if data.description is not None:
        cat.description = data.description
    if data.sort_order is not None:
        cat.sort_order = data.sort_order
    db.commit()
    db.refresh(cat)
    return {
        "code": 200,
        "message": "分类更新成功",
        "data": CategoryResponse.model_validate(cat).model_dump()
    }


@router.delete("/course-group-categories/{category_id}", response_model=dict)
def delete_category(
    category_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """删除课程组分类"""
    cat = db.query(CourseGroupCategory).filter(CourseGroupCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="分类不存在")
    # 检查是否有课程组引用此分类
    from app.models.course_group import CourseGroup
    linked = db.query(CourseGroup).filter(CourseGroup.category_id == category_id).first()
    if linked:
        raise HTTPException(status_code=400, detail=f"该分类下有关联的课程组「{linked.name}」，无法删除")
    db.delete(cat)
    db.commit()
    return {"code": 200, "message": "分类已删除"}
