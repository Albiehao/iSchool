"""选课相关 API 路由（按课程组选课+单课程选课）"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import exists
from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.enrollment import CourseEnrollment
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.models.progress import CourseProgress
from app.models.course_group import CourseGroup
from app.models.group_enrollment import GroupEnrollment

router = APIRouter(tags=["选课"])

# ─────────────────── 单课程选课/退选 ───────────────────


@router.post("/enrollments/course/{course_id}", response_model=dict)
def enroll_course(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """单课程选课（独立课程）"""
    course = db.query(Course).filter(Course.id == course_id, Course.is_deleted == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    existing = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.id,
        CourseEnrollment.course_id == course_id,
    ).first()
    if existing:
        return {"code": 200, "message": "已选过该课程"}

    db.add(CourseEnrollment(user_id=current_user.id, course_id=course_id))
    db.commit()
    return {"code": 200, "message": "选课成功"}


@router.delete("/enrollments/course/{course_id}", response_model=dict)
def unenroll_course(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """单课程退选"""
    deleted = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.id,
        CourseEnrollment.course_id == course_id,
    ).delete(synchronize_session=False)
    db.commit()
    return {"code": 200, "message": "退选成功" if deleted else "未选该课程"}

# ─────────────────── 课程组选课/退选 ───────────────────


@router.post("/enrollments/group/{group_id}", response_model=dict)
def enroll_group(
    group_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """按课程组选课：创建 GroupEnrollment + 为组内所有未选课程创建 CourseEnrollment"""
    group = db.query(CourseGroup).filter(CourseGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="课程组不存在")

    # 创建或已存在 GroupEnrollment
    existing_ge = db.query(GroupEnrollment).filter(
        GroupEnrollment.user_id == current_user.id,
        GroupEnrollment.group_id == group_id,
    ).first()
    if not existing_ge:
        db.add(GroupEnrollment(user_id=current_user.id, group_id=group_id))

    courses = db.query(Course).filter(
        Course.course_group_id == group_id,
        Course.is_deleted == False,
    ).all()

    enrolled_count = 0
    for course in courses:
        existing = db.query(CourseEnrollment).filter(
            CourseEnrollment.user_id == current_user.id,
            CourseEnrollment.course_id == course.id,
        ).first()
        if not existing:
            db.add(CourseEnrollment(user_id=current_user.id, course_id=course.id))
            enrolled_count += 1

    db.commit()
    return {"code": 200, "message": f"选课成功，已添加 {enrolled_count} 门课程"}


@router.delete("/enrollments/group/{group_id}", response_model=dict)
def unenroll_group(
    group_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """按课程组退选：删除 GroupEnrollment + 删除组内所有课程的 CourseEnrollment"""
    # 删除 GroupEnrollment
    db.query(GroupEnrollment).filter(
        GroupEnrollment.user_id == current_user.id,
        GroupEnrollment.group_id == group_id,
    ).delete(synchronize_session=False)

    # 删除组内课程的 CourseEnrollment
    course_ids = [
        c.id for c in db.query(Course).filter(
            Course.course_group_id == group_id,
            Course.is_deleted == False,
        ).all()
    ]
    deleted = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.id,
        CourseEnrollment.course_id.in_(course_ids),
    ).delete(synchronize_session=False)
    db.commit()
    return {"code": 200, "message": f"退选成功，已移除 {deleted} 门课程"}


@router.get("/enrollments/group/{group_id}", response_model=dict)
def check_group_enrollment(
    group_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """检查当前用户是否已选某课程组"""
    enrolled = db.query(exists().where(
        GroupEnrollment.user_id == current_user.id,
        GroupEnrollment.group_id == group_id,
    )).scalar()
    return {"code": 200, "data": {"enrolled": bool(enrolled)}}


@router.get("/enrollments/check/{course_id}", response_model=dict)
def check_enrollment(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """检查当前用户是否已选课（查课程所属组是否有选课记录）"""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return {"code": 200, "data": {"enrolled": False}}
    # 检查该课程所属组是否有任何已选课
    group_id = course.course_group_id
    if not group_id:
        # 没有分组：检查该课程自身的选课记录
        enrolled = db.query(exists().where(
            CourseEnrollment.user_id == current_user.id,
            CourseEnrollment.course_id == course_id,
        )).scalar()
    else:
        # 有分组：检查该组下是否有已选课程
        enrolled = db.query(exists().where(
            CourseEnrollment.user_id == current_user.id,
            CourseEnrollment.course_id.in_(
                db.query(Course.id).filter(
                    Course.course_group_id == group_id,
                    Course.is_deleted == False,
                )
            ),
        )).scalar()
    return {"code": 200, "data": {"enrolled": bool(enrolled)}}


@router.get("/my-courses", response_model=dict)
def get_my_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户已选课程列表（含进度），标记 enrollment_type"""
    enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.id,
    ).order_by(CourseEnrollment.created_at.desc()).all()

    # 获取当前用户已选的 GroupEnrollment
    my_group_enrollments = {
        ge.group_id
        for ge in db.query(GroupEnrollment).filter(
            GroupEnrollment.user_id == current_user.id
        ).all()
    }

    results = []
    for e in enrollments:
        course = db.query(Course).filter(Course.id == e.course_id, Course.is_deleted == False).first()
        if not course:
            continue
        chapter_count = db.query(CourseChapter).filter(
            CourseChapter.course_id == course.id
        ).count()
        progress = db.query(CourseProgress).filter(
            CourseProgress.user_id == current_user.id,
            CourseProgress.course_id == course.id,
        ).order_by(CourseProgress.last_played_at.desc().nullslast()).first()
        group_name = None
        group_cover_image = None
        enrollment_type = "individual"
        if course.course_group_id:
            group = db.query(CourseGroup).filter(CourseGroup.id == course.course_group_id).first()
            if group:
                group_name = group.name
                group_cover_image = group.cover_image
                if course.course_group_id in my_group_enrollments:
                    enrollment_type = "group"
        results.append({
            "id": course.id,
            "name": course.name,
            "description": course.description,
            "cover_image": course.cover_image,
            "course_group_id": course.course_group_id,
            "group_name": group_name,
            "group_cover_image": group_cover_image,
            "chapter_count": chapter_count,
            "progress_percent": progress.progress_percent if progress else 0,
            "is_completed": progress.is_completed if progress else False,
            "last_played_at": progress.last_played_at.isoformat() if progress and progress.last_played_at else None,
            "enrollment_type": enrollment_type,
        })

    return {"code": 200, "data": results}
