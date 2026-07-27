"""FastAPI 主入口"""
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.core.init_db import init_database as init_db
from app.api.v1.courses import router as courses_router
from app.api.v1.course_groups import router as course_groups_router
from app.api.v1.notes import router as notes_router
from app.api.v1.webdav_sources import router as webdav_sources_router
from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.config import router as config_router
from app.api.v1.storage import router as storage_router
from app.api.v1.subjects import router as subjects_router
from app.api.v1.course_categories import router as course_categories_router
from app.api.v1.course_chapters import router as course_chapters_router
from app.api.v1.course_group_categories import router as course_group_categories_router
from app.api.v1.enrollments import router as enrollments_router
from app.api.v1.plugins import router as plugins_router
from app.api.v1.logs import router as logs_router
from app.api.v1.scan_tasks import router as scan_tasks_router
from app.api.v1.vocab import router as vocab_router
from app.api.v1.study import router as study_router
from app.api.v1.ai import router as ai_router
from app.api.v1.mobile import router as mobile_router
from app.api.v1.tasks import router as tasks_router
from app.api.v1.tasks_public import router as tasks_public_router
from app.api.v1.study_extras import router as study_extras_router
from sqlalchemy.orm import Session
from app.core.database import get_db, DATA_DIR
from app.core.auth import require_admin
from app.models.course import Course
from app.models.course_group import CourseGroup
from app.models.user import User
from app.models.webdav_source import WebDAVSource
from app.models.system_log import SystemLog
from fastapi.responses import FileResponse
import os

# 创建 FastAPI 应用
app = FastAPI(
    title="iSchool 在线课堂系统",
    description="在线课堂视频播放系统 API",
    version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(courses_router, prefix="/api/v1")
app.include_router(course_groups_router, prefix="/api/v1")
app.include_router(notes_router, prefix="/api/v1")
app.include_router(webdav_sources_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(config_router, prefix="/api/v1")
app.include_router(storage_router, prefix="/api/v1")
app.include_router(subjects_router, prefix="/api/v1")
app.include_router(course_categories_router, prefix="/api/v1")
app.include_router(course_chapters_router, prefix="/api/v1")
app.include_router(course_group_categories_router, prefix="/api/v1")
app.include_router(enrollments_router, prefix="/api/v1")
app.include_router(plugins_router, prefix="/api/v1")
app.include_router(logs_router, prefix="/api/v1")
app.include_router(scan_tasks_router, prefix="/api/v1")
app.include_router(vocab_router, prefix="/api/v1")
app.include_router(study_router, prefix="/api/v1")
app.include_router(ai_router, prefix="/api/v1")
app.include_router(mobile_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(tasks_public_router, prefix="/api/v1")
app.include_router(study_extras_router, prefix="/api/v1")

AVATARS_DIR = os.path.join(DATA_DIR, "avatars")


@app.get("/api/v1/user-avatars/{filename}")
async def get_avatar_compat(filename: str):
    """向后兼容：供旧头像URL使用"""
    avatar_path = os.path.join(AVATARS_DIR, filename)
    if os.path.exists(avatar_path):
        return FileResponse(avatar_path)
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail="头像不存在")


@app.get("/api/v1/admin/stats", dependencies=[Depends(require_admin)])
def admin_stats(db: Session = Depends(get_db)):
    """管理员仪表盘统计数据"""
    from sqlalchemy import func
    course_count = db.query(func.count(Course.id)).scalar() or 0
    group_count = db.query(func.count(CourseGroup.id)).scalar() or 0
    user_count = db.query(func.count(User.id)).scalar() or 0
    source_count = db.query(func.count(WebDAVSource.id)).scalar() or 0
    log_count = db.query(func.count(SystemLog.id)).scalar() or 0
    return {
        "code": 200,
        "data": {
            "course_count": course_count,
            "group_count": group_count,
            "user_count": user_count,
            "source_count": source_count,
            "log_count": log_count,
        }
    }


@app.on_event("startup")
def startup_event():
    """应用启动时初始化数据库，并挂载所有已启用的 WebDAV 源"""
    # 初始化实时日志流捕获（必须在其他日志输出之前）
    from app.services.log_stream import setup_log_stream
    setup_log_stream()
    init_db()
    print("数据库初始化完成")
    # 发现并注册所有内置插件
    try:
        from app.plugins import discover_builtin
        count = discover_builtin()
        print(f"插件系统就绪，已注册 {count} 个插件")
    except Exception as e:
        print(f"[startup] 插件发现阶段异常: {e}")
    # 延迟导入避免循环依赖
    try:
        from app.services.webdav_service import mount_all_enabled_on_startup
        mount_all_enabled_on_startup()
    except Exception as e:
        # 挂载失败不阻塞 API 启动
        print(f"[startup] WebDAV 挂载阶段异常: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时卸载所有 WebDAV 源"""
    try:
        from app.services.webdav_service import unmount_all_on_shutdown
        unmount_all_on_shutdown()
    except Exception as e:
        print(f"[shutdown] WebDAV 卸载阶段异常: {e}")
    from app.services.media_proxy import close_media_proxy_client
    await close_media_proxy_client()


@app.get("/")
def root():
    """根路径"""
    return {
        "message": "iSchool 在线课堂系统 API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "ok"}
