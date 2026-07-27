# course_groups.py - CourseGroup API routes
from typing import Optional
import os
import logging
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db, DATA_DIR
from app.schemas.course_group import (
    CourseGroupCreate,
    CourseGroupUpdate,
    CourseGroupResponse,
    CourseGroupListResponse
)
from app.services import course_group_service, course_service
from app.core.auth import require_admin, get_current_user
from app.models.user import User
from app.models.scan_task import ScanTask
from app.models.course_group import CourseGroup

router = APIRouter()

COVERS_DIR = os.path.join(DATA_DIR, "covers")


@router.get("/course-groups", response_model=dict)
def get_course_groups(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    is_active: Optional[bool] = Query(None, description="是否启用"),
    db: Session = Depends(get_db)
):
    """获取课程组列表"""
    result = course_group_service.get_course_groups(
        db, page=page, page_size=page_size,
        search=search, is_active=is_active
    )
    return {
        "code": 200,
        "message": "success",
        "data": result.model_dump()
    }


@router.get("/course-groups/my", response_model=dict)
def get_my_course_groups(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户创建的课程组"""
    groups = db.query(CourseGroup).filter(
        CourseGroup.uploader_id == current_user.id
    ).order_by(CourseGroup.created_at.desc()).all()
    return {
        "code": 200,
        "data": [CourseGroupResponse.model_validate(g).model_dump() for g in groups]
    }


@router.get("/course-groups/{group_id}", response_model=dict)
def get_course_group(group_id: str, db: Session = Depends(get_db)):
    """获取课程组详情"""
    group = course_group_service.get_course_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="课程组不存在")

    # 封面回退：课程组无封面时取组内第一个有封面的课程的cover_image
    if not group.cover_image:
        from app.models.course import Course
        first = db.query(Course).filter(
            Course.course_group_id == group_id,
            Course.is_deleted == False,
            Course.cover_image.isnot(None),
        ).order_by(Course.sort_order).first()
        if first and first.cover_image:
            group.cover_image = first.cover_image

    return {
        "code": 200,
        "message": "success",
        "data": CourseGroupResponse.model_validate(group).model_dump()
    }


@router.post("/course-groups", response_model=dict)
def create_course_group(
    data: CourseGroupCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建课程组（普通用户也可创建）"""
    try:
        group = course_group_service.create_course_group(db, data, uploader_id=current_user.id)
        return {
            "code": 200,
            "message": "课程组创建成功",
            "data": CourseGroupResponse.model_validate(group).model_dump()
        }
    except ValueError as e:
        logging.error(f"创建课程组失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/course-groups/{group_id}", response_model=dict, dependencies=[Depends(require_admin)])
def update_course_group(
    group_id: str,
    data: CourseGroupUpdate,
    db: Session = Depends(get_db)
):
    """更新课程组"""
    try:
        group = course_group_service.update_course_group(db, group_id, data)
        if not group:
            raise HTTPException(status_code=404, detail="课程组不存在")
        return {
            "code": 200,
            "message": "课程组更新成功",
            "data": CourseGroupResponse.model_validate(group).model_dump()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/course-groups/{group_id}", response_model=dict, dependencies=[Depends(require_admin)])
def delete_course_group(
    group_id: str,
    delete_courses: bool = Query(False, description="是否同时删除关联的课程"),
    db: Session = Depends(get_db)
):
    """删除课程组"""
    success = course_group_service.delete_course_group(db, group_id, delete_courses)
    if not success:
        raise HTTPException(status_code=404, detail="课程组不存在")
    return {
        "code": 200,
        "message": "课程组删除成功",
        "data": None
    }


@router.post("/course-groups/{group_id}/scan", response_model=dict, dependencies=[Depends(require_admin)])
def scan_course_group(group_id: str, db: Session = Depends(get_db)):
    """扫描课程组文件夹（提交到任务队列）"""
    group = db.query(CourseGroup).filter(CourseGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="课程组不存在")

    # 创建扫描任务
    task = ScanTask(
        scan_type="course_group",
        target_id=group_id,
        target_name=group.name,
        status="pending",
        message=f"即将扫描课程组: {group.name}",
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # 后台执行
    import threading
    from app.api.v1.scan_tasks import _run_scan
    thread = threading.Thread(
        target=_run_scan,
        args=(task.id, "course_group", None, group_id),
        daemon=True,
    )
    thread.start()

    return {
        "code": 200,
        "message": "扫描任务已提交",
        "data": {
            "task_id": task.id,
            "status": "pending",
            "target_name": group.name,
            "message": f"课程组 [{group.name}] 扫描已加入队列",
        }
    }


@router.post("/course-groups/{group_id}/refresh", response_model=dict, dependencies=[Depends(require_admin)])
def refresh_course_group_stats(group_id: str, db: Session = Depends(get_db)):
    """刷新课程组统计数据"""
    try:
        course_group_service.update_group_stats(db, group_id)
        group = course_group_service.get_course_group_by_id(db, group_id)
        if not group:
            raise HTTPException(status_code=404, detail="课程组不存在")
        return {
            "code": 200,
            "message": "统计数据已刷新",
            "data": CourseGroupResponse.model_validate(group).model_dump()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/course-groups/{group_id}/add-course/{course_id}", response_model=dict)
def add_course_to_group(
    group_id: str,
    course_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """向课程组添加课程（仅组创建者可操作）"""
    group = db.query(CourseGroup).filter(CourseGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="课程组不存在")
    if group.uploader_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="只有组创建者可以添加课程")

    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    course.course_group_id = group_id
    db.commit()
    return {"code": 200, "message": "课程已添加到课程组"}


@router.delete("/course-groups/{group_id}/remove-course/{course_id}", response_model=dict)
def remove_course_from_group(
    group_id: str,
    course_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """从课程组移除课程（仅组创建者可操作）"""
    group = db.query(CourseGroup).filter(CourseGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="课程组不存在")
    if group.uploader_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="只有组创建者可以移除课程")

    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    if course.course_group_id != group_id:
        raise HTTPException(status_code=400, detail="该课程不属于此课程组")

    course.course_group_id = None
    db.commit()
    return {"code": 200, "message": "课程已从课程组移除"}


@router.get("/course-groups/{group_id}/courses", response_model=dict)
def get_courses_by_group(
    group_id: str,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(12, ge=1, le=100, description="每页数量"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    db: Session = Depends(get_db)
):
    """获取课程组下的课程列表"""
    # 检查课程组是否存在
    group = course_group_service.get_course_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="课程组不存在")

    result = course_service.get_courses_by_group(
        db, group_id, page=page, page_size=page_size, search=search
    )
    return {
        "code": 200,
        "message": "success",
        "data": result.model_dump()
    }


@router.get("/course-groups/{group_id}/folders", response_model=dict)
def get_course_folders_by_group(group_id: str, db: Session = Depends(get_db)):
    """获取课程组下的文件夹列表"""
    # 检查课程组是否存在
    group = course_group_service.get_course_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="课程组不存在")

    folders = course_service.get_course_folders_by_group(db, group_id)
    return {
        "code": 200,
        "message": "success",
        "data": folders
    }


@router.post("/course-groups/{group_id}/cover", response_model=dict, dependencies=[Depends(require_admin)])
async def upload_course_group_cover(
    group_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """上传课程组封面图片"""
    group = course_group_service.get_course_group_by_id(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="课程组不存在")

    # 校验文件类型
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    os.makedirs(COVERS_DIR, exist_ok=True)
    # 用 group_id 做文件名，统一 jpg
    cover_filename = f"{group_id}.jpg"
    cover_path = os.path.join(COVERS_DIR, cover_filename)

    contents = await file.read()
    # 限制 10MB
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小不能超过 10MB")

    with open(cover_path, "wb") as f:
        f.write(contents)

    cover_url = f"/api/v1/course-covers/{cover_filename}"
    group.cover_image = cover_url
    db.commit()

    return {
        "code": 200,
        "message": "封面上传成功",
        "data": {"cover_image": cover_url}
    }


@router.get("/course-covers/{filename}")
def get_course_group_cover(filename: str):
    """获取课程组封面图片"""
    cover_path = os.path.join(COVERS_DIR, filename)
    if os.path.exists(cover_path):
        return FileResponse(
            cover_path,
            media_type="image/jpeg",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"}
        )
    raise HTTPException(status_code=404, detail="封面不存在")
