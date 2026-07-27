"""课程服务"""
import os
import uuid
import math
from typing import Optional
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.schemas.course import CourseResponse, CourseListResponse


def generate_id() -> str:
    """生成 UUID"""
    return str(uuid.uuid4())


def get_courses(
    db: Session,
    page: int = 1,
    page_size: int = 12,
    folder_name: Optional[str] = None,
    search: Optional[str] = None,
    subject_id: Optional[str] = None,
    category_id: Optional[str] = None,
    course_group_id: Optional[str] = None
) -> CourseListResponse:
    """获取课程列表"""
    query = db.query(Course).options(
        joinedload(Course.subject),
        joinedload(Course.category)
    ).filter(Course.is_deleted == False)

    # 文件夹筛选（兼容旧数据）
    if folder_name:
        query = query.filter(Course.folder_name == folder_name)

    # 科目筛选
    if subject_id:
        query = query.filter(Course.subject_id == subject_id)

    # 分类筛选
    if category_id:
        query = query.filter(Course.category_id == category_id)

    # 课程组筛选
    if course_group_id is not None:
        if course_group_id == '__none__':
            query = query.filter(Course.course_group_id.is_(None))
        else:
            query = query.filter(Course.course_group_id == course_group_id)

    # 搜索关键词
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Course.name.ilike(search_pattern),
                Course.description.ilike(search_pattern)
            )
        )

    # 统计总数
    total = query.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 1

    # 分页
    courses = query.order_by(Course.sort_order, Course.created_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    # 构建响应（附带章节数量）
    items = []
    for c in courses:
        resp = CourseResponse.model_validate(c).model_dump()
        chapter_count = db.query(CourseChapter).filter(CourseChapter.course_id == c.id).count()
        total_duration = db.query(func.sum(CourseChapter.duration)).filter(
            CourseChapter.course_id == c.id
        ).scalar() or 0
        resp["chapter_count"] = chapter_count
        resp["total_duration"] = float(total_duration)
        items.append(resp)

    return CourseListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


def get_course_by_id(db: Session, course_id: str) -> Optional[Course]:
    """根据 ID 获取课程"""
    return db.query(Course).options(
        joinedload(Course.subject),
        joinedload(Course.category)
    ).filter(Course.id == course_id, Course.is_deleted == False).first()


def create_course(db: Session, course_data) -> Course:
    """创建课程"""
    course = Course(
        id=course_data.id or generate_id(),
        name=course_data.name,
        description=getattr(course_data, 'description', None),
        subject_id=getattr(course_data, 'subject_id', None),
        category_id=getattr(course_data, 'category_id', None),
        cover_image=getattr(course_data, 'cover_image', None),
        sort_order=getattr(course_data, 'sort_order', 0),
        course_group_id=getattr(course_data, 'course_group_id', None),
        source_type=getattr(course_data, 'source_type', 'local'),
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def get_or_create_course(db: Session, course_data, course_group_id: Optional[str] = None) -> tuple:
    """获取或创建课程（兼容旧扫描流程，新数据直接创建）"""
    if hasattr(course_data, 'file_path') and course_data.file_path:
        existing = db.query(Course).filter(Course.file_path == course_data.file_path).first()
        if existing:
            existing.name = course_data.name
            if course_group_id:
                existing.course_group_id = course_group_id
            db.commit()
            db.refresh(existing)
            return existing, False
    course = create_course(db, course_data)
    return course, True


def delete_course(db: Session, course_id: str) -> bool:
    """删除课程"""
    course = db.query(Course).filter(Course.id == course_id).first()
    if course:
        db.delete(course)
        db.commit()
        return True
    return False


def get_all_folder_names(db: Session) -> list[str]:
    """获取所有文件夹名称"""
    results = db.query(Course.folder_name).distinct().all()
    return [r[0] for r in results if r[0]]


def get_courses_by_group(
    db: Session,
    group_id: str,
    page: int = 1,
    page_size: int = 12,
    search: Optional[str] = None
) -> CourseListResponse:
    """获取课程组下的课程列表"""
    query = db.query(Course).options(
        joinedload(Course.subject),
        joinedload(Course.category)
    ).filter(Course.course_group_id == group_id, Course.is_deleted == False)

    if search:
        search_pattern = f"%{search}%"
        query = query.filter(Course.name.ilike(search_pattern))

    total = query.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 1

    courses = query.order_by(Course.name).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    items = []
    for c in courses:
        resp = CourseResponse.model_validate(c).model_dump()
        chapter_count = db.query(CourseChapter).filter(CourseChapter.course_id == c.id).count()
        total_duration = db.query(func.sum(CourseChapter.duration)).filter(
            CourseChapter.course_id == c.id
        ).scalar() or 0
        resp["chapter_count"] = chapter_count
        resp["total_duration"] = float(total_duration)
        items.append(resp)

    return CourseListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


def get_course_folders_by_group(db: Session, group_id: str) -> list[dict]:
    """获取课程组下所有课程的文件夹列表"""
    from app.models.course_folder import CourseFolder
    from app.models.course_chapter import CourseChapter

    folders = db.query(CourseFolder).join(
        Course, CourseFolder.course_id == Course.id
    ).filter(
        Course.course_group_id == group_id,
        Course.is_deleted == False
    ).order_by(CourseFolder.sort_order).all()

    result = []
    seen = set()
    for f in folders:
        label = f.label or os.path.basename(f.folder_path)
        if label in seen:
            continue
        seen.add(label)
        chapter_count = db.query(func.count(CourseChapter.id)).filter(
            CourseChapter.folder_id == f.id
        ).scalar() or 0
        result.append({"name": label, "count": chapter_count})
    return result
