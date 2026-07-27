# init_db.py - Database initialization
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.core.database import engine, Base, DATA_DIR, SessionLocal
from app.models.system_config import SystemConfig
from app.models.webdav_source import WebDAVSource
from app.models.local_storage import LocalStorage
from app.core.auth import hash_password

# 仅保留仍有代码引用的有效配置项
# 移除项（均已废弃，全代码库零引用）：
#   auto_scan_enabled, scan_interval_minutes, supported_formats,
#   page_size, nas_mount_path, nas_type
DEFAULT_CONFIGS = [
    {"config_key": "video_folder_path", "config_value": os.environ.get("ISCHOOL_VIDEO_DIR") or r"G:\Videos", "description": "视频文件扫描路径"},
]


def _migrate_schema(session):
    """迁移旧表结构到新版本"""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()

    # ===== 迁移：scan_tasks 新增 scan_type / target_id / target_name =====
    st_cols = []
    if "scan_tasks" in existing_tables:
        st_cols = [c["name"] for c in inspector.get_columns("scan_tasks")]
        if "scan_type" not in st_cols:
            try:
                session.execute(text("ALTER TABLE scan_tasks ADD COLUMN scan_type VARCHAR(20) DEFAULT 'folder'"))
                session.execute(text("ALTER TABLE scan_tasks ADD COLUMN target_id VARCHAR(36)"))
                session.execute(text("ALTER TABLE scan_tasks ADD COLUMN target_name VARCHAR(255)"))
                print("[init_db] Migrated scan_tasks: added scan_type / target_id / target_name columns")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add scan_tasks columns: {e}")

    # ===== 迁移：scan_tasks 新增 scan_phase / thread_progress =====
    if "scan_tasks" in existing_tables and "scan_phase" not in st_cols:
        try:
            session.execute(text("ALTER TABLE scan_tasks ADD COLUMN scan_phase VARCHAR(20) DEFAULT ''"))
            session.execute(text("ALTER TABLE scan_tasks ADD COLUMN thread_progress TEXT DEFAULT ''"))
            print("[init_db] Migrated scan_tasks: added scan_phase / thread_progress columns")
        except Exception as e:
            session.rollback()
            session.commit()
            print(f"[init_db] Warning: could not add scan_phase columns: {e}")

    # ===== 迁移：scan_tasks 新增 task_type / task_params =====
    if "scan_tasks" in existing_tables and "task_type" not in st_cols:
        try:
            session.execute(text("ALTER TABLE scan_tasks ADD COLUMN task_type VARCHAR(30) DEFAULT 'scan'"))
            session.execute(text("ALTER TABLE scan_tasks ADD COLUMN task_params VARCHAR(1000)"))
            # 已有记录的 task_type 设为 'scan'
            session.execute(text("UPDATE scan_tasks SET task_type = 'scan' WHERE task_type IS NULL"))
            print("[init_db] Migrated scan_tasks: added task_type / task_params columns")
        except Exception as e:
            session.rollback()
            session.commit()
            print(f"[init_db] Warning: could not add task_type columns: {e}")

    # ===== 如果 users 表已存在，说明已经是新版，跳过整表迁移 =====
    # 给 course_progress 加 chapter_id 列 =====
    if "course_progress" in existing_tables:
        prog_cols = [c["name"] for c in inspector.get_columns("course_progress")]
        if "chapter_id" not in prog_cols:
            try:
                session.execute(text("ALTER TABLE course_progress ADD COLUMN chapter_id VARCHAR(36)"))
                print("[init_db] Migrated course_progress: added chapter_id column")
            except Exception as e:
                print(f"[init_db] Warning: could not add chapter_id: {e}")

    if "courses" in existing_tables:
        course_cols = [c["name"] for c in inspector.get_columns("courses")]
        # ===== 补全 courses 缺失列 =====
        missing_course_columns = [
            ("subject_id", "VARCHAR(36)"),
            ("category_id", "VARCHAR(36)"),
            ("cover_image", "VARCHAR(1024)"),
            ("sort_order", "INTEGER DEFAULT 0"),
        ]
        for col_name, col_type in missing_course_columns:
            if col_name not in course_cols:
                try:
                    session.execute(text(f"ALTER TABLE courses ADD COLUMN {col_name} {col_type}"))
                    print(f"[init_db] Migrated courses: added {col_name} column")
                except Exception as e:
                    print(f"[init_db] Warning: could not add {col_name}: {e}")
                    session.rollback()
                    session.commit()

        # ===== 修复 courses.file_path 可空性（新模型解耦视频文件） =====
        try:
            course_cols_info = inspector.get_columns("courses")
            fp_col = next((c for c in course_cols_info if c["name"] == "file_path"), None)
            if fp_col and fp_col.get("nullable") is False:
                    print("[init_db] Migrating courses: making file_path nullable...")
                    session.execute(text("ALTER TABLE courses RENAME TO courses_old"))
                    # 新版表定义（file_path 可空）
                    session.execute(text("""
                        CREATE TABLE courses (
                            id VARCHAR(36) PRIMARY KEY,
                            name VARCHAR(255) NOT NULL,
                            description VARCHAR(1000),
                            subject_id VARCHAR(36),
                            category_id VARCHAR(36),
                            cover_image VARCHAR(1024),
                            sort_order INTEGER DEFAULT 0,
                            file_path VARCHAR(1024),
                            file_name VARCHAR(255),
                            duration FLOAT DEFAULT 0,
                            file_size INTEGER DEFAULT 0,
                            thumbnail_path VARCHAR(1024),
                            folder_name VARCHAR(255),
                            source_type VARCHAR(20) DEFAULT 'local',
                            course_group_id VARCHAR(36),
                            created_at DATETIME,
                            updated_at DATETIME,
                            is_deleted BOOLEAN DEFAULT FALSE
                        )
                    """))
                    session.execute(text("""
                        INSERT INTO courses SELECT * FROM courses_old
                    """))
                    session.execute(text("DROP TABLE courses_old"))
                    print("[init_db] Migrated courses: file_path is now nullable")
        except Exception as e:
            session.rollback()
            session.commit()
            print(f"[init_db] Warning: could not migrate courses file_path nullable: {e}")

    # ===== 数据迁移：旧 courses 表中的 file 字段迁移到 course_chapters =====
    if "courses" in existing_tables and "course_chapters" in existing_tables:
        chapter_count = session.execute(text("SELECT COUNT(*) FROM course_chapters")).scalar()
        if chapter_count == 0:
            try:
                # 找出有 file_path 的旧课程
                old_courses = session.execute(text(
                    "SELECT id, name, file_path, file_name, duration, file_size FROM courses WHERE file_path IS NOT NULL"
                )).fetchall()
                migrated = 0
                for row in old_courses:
                    c_id, c_name, c_path, c_fname, c_dur, c_size = row
                    exists = session.execute(text(
                        "SELECT COUNT(*) FROM course_chapters WHERE course_id = :cid AND file_path = :fp"),
                        {"cid": c_id, "fp": c_path}
                    ).scalar()
                    if exists == 0 and c_path:
                        ch_id = str(uuid.uuid4())
                        session.execute(text("""
                            INSERT INTO course_chapters (id, course_id, name, file_path, file_name, duration, file_size, sort_order, created_at)
                            VALUES (:id, :cid, :name, :fp, :fn, :dur, :fs, 0, CURRENT_TIMESTAMP)
                        """), {
                            "id": ch_id, "cid": c_id, "name": c_name or "",
                            "fp": c_path, "fn": c_fname or "",
                            "dur": c_dur or 0, "fs": c_size or 0
                        })
                        migrated += 1
                session.commit()
                print(f"[init_db] Migrated {migrated} old courses to course_chapters")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: course->chapter migration skipped: {e}")

    # ===== 通用列迁移（users 表已存在时也要执行） =====
    if "users" in existing_tables:
        user_cols = [c["name"] for c in inspector.get_columns("users")]
        if "email" not in user_cols:
            session.execute(text("ALTER TABLE users ADD COLUMN email VARCHAR(255)"))
            session.execute(text("ALTER TABLE users ADD COLUMN email_verified BOOLEAN DEFAULT 0"))
            print("[init_db] Migrated users: added email / email_verified columns")

        verification_cols = (
            [c["name"] for c in inspector.get_columns("email_verification_codes")]
            if "email_verification_codes" in existing_tables else []
        )
        if verification_cols and "purpose" not in verification_cols:
            session.execute(text(
                "ALTER TABLE email_verification_codes ADD COLUMN purpose VARCHAR(32) NOT NULL DEFAULT 'register'"
            ))
            print("[init_db] Migrated email verification codes: added purpose")

        totp_columns = [
            ("totp_secret_encrypted", "TEXT"),
            ("totp_enabled", "BOOLEAN NOT NULL DEFAULT FALSE"),
            ("totp_recovery_codes", "TEXT"),
        ]
        for col_name, col_type in totp_columns:
            if col_name not in user_cols:
                try:
                    session.execute(text(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}"))
                    print(f"[init_db] Migrated users: added {col_name} column")
                except Exception as e:
                    session.rollback()
                    session.commit()
                    print(f"[init_db] Warning: could not add users.{col_name}: {e}")

    # ===== 给 course_notes 加 chapter_id 列 =====
    if "course_notes" in existing_tables:
        note_cols = [c["name"] for c in inspector.get_columns("course_notes")]
        if "chapter_id" not in note_cols:
            try:
                session.execute(text(
                    "ALTER TABLE course_notes ADD COLUMN chapter_id VARCHAR(36) REFERENCES course_chapters(id) ON DELETE CASCADE"
                ))
                session.execute(text(
                    "CREATE INDEX IF NOT EXISTS ix_course_notes_chapter_id ON course_notes(chapter_id)"
                ))
                print("[init_db] Migrated course_notes: added chapter_id column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add chapter_id to course_notes: {e}")

    # ===== 给 course_notes 加 user_id 列 =====
    if "course_notes" in existing_tables:
        note_cols = [c["name"] for c in inspector.get_columns("course_notes")]
        if "user_id" not in note_cols:
            session.execute(text(
                "ALTER TABLE course_notes ADD COLUMN user_id VARCHAR(36) REFERENCES users(id) ON DELETE CASCADE"
            ))
            if session.execute(text("SELECT COUNT(*) FROM users")).scalar() > 0:
                first_user = session.execute(text("SELECT id FROM users LIMIT 1")).scalar()
                session.execute(text(f"UPDATE course_notes SET user_id = :uid WHERE user_id IS NULL"),
                              {"uid": first_user})
            print("[init_db] Migrated course_notes: added user_id column")

    # ===== 迁移：新增课程组分类表 =====
    if "course_group_categories" not in existing_tables:
        try:
            session.execute(text("""
                CREATE TABLE course_group_categories (
                    id VARCHAR(36) PRIMARY KEY,
                    name VARCHAR(255) NOT NULL UNIQUE,
                    description VARCHAR(500),
                    sort_order INTEGER DEFAULT 0,
                    created_at DATETIME,
                    updated_at DATETIME
                )
            """))
            print("[init_db] Created course_group_categories table")
        except Exception as e:
            session.rollback()
            session.commit()
            print(f"[init_db] Warning: could not create course_group_categories: {e}")

    # ===== 迁移：course_groups 新增 category_id / uploader_id =====
    if "course_groups" in existing_tables:
        cg_cols = [c["name"] for c in inspector.get_columns("course_groups")]
        if "category_id" not in cg_cols:
            try:
                session.execute(text("ALTER TABLE course_groups ADD COLUMN category_id VARCHAR(36)"))
                print("[init_db] Migrated course_groups: added category_id column")
            except Exception as e:
                session.rollback()
                session.commit()
        if "uploader_id" not in cg_cols:
            try:
                session.execute(text("ALTER TABLE course_groups ADD COLUMN uploader_id VARCHAR(36)"))
                print("[init_db] Migrated course_groups: added uploader_id column")
            except Exception as e:
                session.rollback()
                session.commit()
        # 检查 folder_path 是否需要改为可空
        try:
            cg_info_cols = inspector.get_columns("course_groups")
            fp_col = next((c for c in cg_info_cols if c["name"] == "folder_path"), None)
            if fp_col and fp_col.get("nullable") is False:
                    print("[init_db] Migrating course_groups: making folder_path nullable...")
                    session.execute(text("ALTER TABLE course_groups RENAME TO course_groups_old"))
                    session.execute(text("""
                        CREATE TABLE course_groups (
                            id VARCHAR(36) PRIMARY KEY,
                            name VARCHAR(255) NOT NULL UNIQUE,
                            description VARCHAR(500),
                            folder_path VARCHAR(1024),
                            course_count INTEGER DEFAULT 0,
                            total_duration FLOAT DEFAULT 0,
                            sort_order INTEGER DEFAULT 0,
                            is_active BOOLEAN DEFAULT TRUE,
                            category_id VARCHAR(36),
                            uploader_id VARCHAR(36),
                            created_at DATETIME,
                            updated_at DATETIME
                        )
                    """))
                    session.execute(text("""
                        INSERT INTO course_groups SELECT * FROM course_groups_old
                    """))
                    session.execute(text("DROP TABLE course_groups_old"))
                    print("[init_db] Migrated course_groups: folder_path is now nullable")
        except Exception as e:
            session.rollback()
            session.commit()
            print(f"[init_db] Warning: could not migrate course_groups folder_path nullable: {e}")

    # ===== 迁移：courses 新增 uploader_id =====
    if "courses" in existing_tables:
        course_cols = [c["name"] for c in inspector.get_columns("courses")]
        if "uploader_id" not in course_cols:
            try:
                session.execute(text("ALTER TABLE courses ADD COLUMN uploader_id VARCHAR(36)"))
                print("[init_db] Migrated courses: added uploader_id column")
            except Exception as e:
                session.rollback()
                session.commit()

    # ===== 迁移：course_groups 新增 cover_image =====
    if "course_groups" in existing_tables:
        cg_cols = [c["name"] for c in inspector.get_columns("course_groups")]
        if "cover_image" not in cg_cols:
            try:
                session.execute(text("ALTER TABLE course_groups ADD COLUMN cover_image VARCHAR(1024)"))
                print("[init_db] Migrated course_groups: added cover_image column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add cover_image: {e}")

    # ===== 迁移：users 新增 avatar_url =====
    if "users" in existing_tables:
        user_cols = [c["name"] for c in inspector.get_columns("users")]
        if "avatar_url" not in user_cols:
            try:
                session.execute(text("ALTER TABLE users ADD COLUMN avatar_url VARCHAR(1024)"))
                print("[init_db] Migrated users: added avatar_url column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add avatar_url: {e}")

    # ===== 迁移：users 新增 gaze_calibration 列 =====
    if "users" in existing_tables:
        user_cols = [c["name"] for c in inspector.get_columns("users")]
        if "gaze_calibration" not in user_cols:
            try:
                session.execute(text("ALTER TABLE users ADD COLUMN gaze_calibration TEXT"))
                print("[init_db] Migrated users: added gaze_calibration column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add gaze_calibration: {e}")

    # ===== 迁移：daily_activities 新增 focus_seconds 列 ====="
    if "daily_activities" in existing_tables:
        da_cols = [c["name"] for c in inspector.get_columns("daily_activities")]
        if "focus_seconds" not in da_cols:
            try:
                session.execute(text("ALTER TABLE daily_activities ADD COLUMN focus_seconds INTEGER DEFAULT 0"))
                print("[init_db] Migrated daily_activities: added focus_seconds column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add focus_seconds: {e}")

    # ===== 迁移：plugin_bindings 新增 catalog_cache 列 =====
    if "plugin_bindings" in existing_tables:
        pb_cols = [c["name"] for c in inspector.get_columns("plugin_bindings")]
        if "catalog_cache" not in pb_cols:
            try:
                session.execute(text("ALTER TABLE plugin_bindings ADD COLUMN catalog_cache TEXT"))
                print("[init_db] Migrated plugin_bindings: added catalog_cache column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add catalog_cache: {e}")

    # ===== 迁移：api_keys 的 prefix 列大小 =====
    if "api_keys" in existing_tables:
        ak_cols = [c["name"] for c in inspector.get_columns("api_keys")]
        if "prefix" in ak_cols:
            try:
                # 尝试修改列类型（PostgreSQL 语法）
                session.execute(text("ALTER TABLE api_keys ALTER COLUMN prefix TYPE VARCHAR(20)"))
                print("[init_db] Migrated api_keys: prefix column size increased to 20")
            except Exception as e:
                session.rollback()
                session.commit()
                # SQLite 不支持 ALTER COLUMN TYPE，忽略
                print(f"[init_db] Note: could not alter api_keys.prefix (non-critical): {e}")

    # ===== 迁移：daily_tasks 新增任务类型 / 备注 / 学习记录列 =====
    if "daily_tasks" in existing_tables:
        dt_cols = [c["name"] for c in inspector.get_columns("daily_tasks")]
        if "task_type" not in dt_cols:
            try:
                session.execute(text(
                    "ALTER TABLE daily_tasks ADD COLUMN task_type VARCHAR(20) DEFAULT 'video_task'"
                ))
                session.execute(text(
                    "UPDATE daily_tasks SET task_type = 'video_task' WHERE task_type IS NULL"
                ))
                print("[init_db] Migrated daily_tasks: added task_type column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add daily_tasks.task_type: {e}")
        if "notes" not in dt_cols:
            try:
                session.execute(text("ALTER TABLE daily_tasks ADD COLUMN notes TEXT"))
                print("[init_db] Migrated daily_tasks: added notes column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add daily_tasks.notes: {e}")
        if "study_record" not in dt_cols:
            try:
                session.execute(text("ALTER TABLE daily_tasks ADD COLUMN study_record VARCHAR(512)"))
                print("[init_db] Migrated daily_tasks: added study_record column")
            except Exception as e:
                session.rollback()
                session.commit()
                print(f"[init_db] Warning: could not add daily_tasks.study_record: {e}")

    # 如果 users 表已存在，说明已经是新版，跳过整表迁移
    if "users" in existing_tables:
        return True, None

    print("[init_db] Detected old schema, running migration...")

    # 创建 users 表
    from app.models.user import User
    User.__table__.create(bind=engine, checkfirst=True)

    # 从环境变量获取管理员账号
    admin_username = os.environ.get("ADMIN_USERNAME", "admin")
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    admin_id = str(uuid.uuid4())

    admin = User(
        id=admin_id,
        username=admin_username,
        password_hash=hash_password(admin_password),
        display_name="管理员",
        role="admin",
        is_active=True,
    )
    session.add(admin)
    session.commit()
    print(f"[init_db] Admin user '{admin_username}' created (id={admin_id})")

    # 给 course_progress 加 user_id 列
    if "course_progress" in existing_tables:
        prog_cols = [c["name"] for c in inspector.get_columns("course_progress")]
        if "user_id" not in prog_cols:
            session.execute(text(
                "ALTER TABLE course_progress ADD COLUMN user_id VARCHAR(36) REFERENCES users(id) ON DELETE CASCADE"
            ))
            session.execute(text(f"UPDATE course_progress SET user_id = :uid WHERE user_id IS NULL"),
                          {"uid": admin_id})
            print(f"[init_db] Migrated course_progress: set user_id = {admin_id} for existing rows")

    # 重建 course_progress 约束（有 unique=True 改为唯一(course_id, user_id)）
    if "course_progress" in existing_tables:
        from sqlalchemy import inspect as sa_inspect
        try:
            session.execute(text("ALTER TABLE course_progress RENAME TO course_progress_old"))
            session.execute(text("""
                CREATE TABLE course_progress (
                    id VARCHAR(36) PRIMARY KEY,
                    course_id VARCHAR(36) NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
                    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    is_completed BOOLEAN DEFAULT 0,
                    progress_percent FLOAT DEFAULT 0,
                    last_position FLOAT DEFAULT 0,
                    last_played_at DATETIME,
                    completed_at DATETIME,
                    created_at DATETIME,
                    updated_at DATETIME,
                    UNIQUE(course_id, user_id)
                )
            """))
            session.execute(text("""
                INSERT INTO course_progress
                SELECT id, course_id, user_id, is_completed, progress_percent,
                       last_position, last_played_at, completed_at, created_at, updated_at
                FROM course_progress_old
            """))
            session.execute(text("DROP TABLE course_progress_old"))
            print("[init_db] Rebuilt course_progress with composite unique(course_id, user_id)")
        except Exception as e:
            session.rollback()
            print(f"[init_db] Warning: could not rebuild progress table (non-critical): {e}")
            session.commit()

    return True, admin_id


def init_database():
    os.makedirs(DATA_DIR, exist_ok=True)
    print(f"[init_db] Data dir: {DATA_DIR}")

    from app.models import Course, CourseGroup, CourseProgress, SystemConfig, CourseNote, WebDAVSource, User, LocalStorage, EmailVerificationCode, DailyActivity, Subject, CourseCategory, CourseChapter, CourseFolder, PluginBinding, SystemLog, ScanTask, DailyVocabRecord, DailyTask, ApiKey, DailySchedule, Textbook, ReviewStat, LongTermPlan, SprintGoal, GroupEnrollment, QrLoginChallenge  # noqa: F811

    Base.metadata.create_all(bind=engine)
    print("[init_db] Tables created")

    session = SessionLocal()
    admin_id = None
    try:
        # -- 迁移 --
        _, admin_id = _migrate_schema(session)

        # -- 默认配置 --
        inserted = 0
        for cfg in DEFAULT_CONFIGS:
            if not session.query(SystemConfig).filter(SystemConfig.config_key == cfg["config_key"]).first():
                session.add(SystemConfig(**cfg))
                inserted += 1
        session.commit()
        print(f"[init_db] Default configs inserted ({inserted} new)")

        # -- 默认 WebDAV 源（AList） --
        existing = session.query(WebDAVSource).first()
        if not existing:
            src = WebDAVSource(
                id=str(uuid.uuid4()),
                name="alist",
                display_name="AList 主盘",
                url="http://nginx-alist/dav/",
                vendor="other",
                username="admin",
                password_obscured="z_ZqbRaATgZKxOXZLMv6ExvDpzIw_v9i",
                read_only=True,
                is_enabled=True,
            )
            session.add(src)
            session.commit()
            print(f"[init_db] Default WebDAV source 'alist' created (url={src.url})")

        # -- 从环境变量导入本地存储路径 --
        import json
        env_storage = os.environ.get("LOCAL_STORAGE_PATHS", "")
        if env_storage:
            try:
                paths = json.loads(env_storage)
                for entry in paths:
                    alias = entry.get("alias", "")
                    path = entry.get("path", "")
                    if alias and path:
                        existing = session.query(LocalStorage).filter(
                            (LocalStorage.alias == alias) | (LocalStorage.path == path)
                        ).first()
                        if not existing:
                            ls = LocalStorage(
                                id=str(uuid.uuid4()),
                                alias=alias,
                                path=path,
                                description=entry.get("description", ""),
                                is_enabled=True,
                            )
                            session.add(ls)
                            print(f"[init_db] LocalStorage seeded: alias={alias}, path={path}")
                session.commit()
            except json.JSONDecodeError as e:
                print(f"[init_db] LOCAL_STORAGE_PATHS JSON parse error: {e}")

        # -- 打印已注册的存储源清单 --
        local_count = session.query(LocalStorage).count()
        wdav_count = session.query(WebDAVSource).count()
        if local_count > 0:
            print(f"[init_db] 已注册本地存储源 ({local_count} 个):")
            for ls in session.query(LocalStorage).all():
                mounted = os.path.isdir(ls.path) if ls.path else False
                status = "已挂载" if mounted else "未挂载"
                print(f"         /{ls.alias}  ->  {ls.path}  [{status}]")
        if wdav_count > 0:
            print(f"[init_db] 已注册网络存储源 ({wdav_count} 个):")
            for wd in session.query(WebDAVSource).all():
                print(f"         /{wd.name}  ->  {wd.url}")

        # -- 确保 admin 用户存在（无迁移时） --
        admin = session.query(User).filter(User.role == "admin").first()
        if not admin:
            admin_username = os.environ.get("ADMIN_USERNAME", "admin")
            admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
            admin = User(
                id=str(uuid.uuid4()),
                username=admin_username,
                password_hash=hash_password(admin_password),
                display_name="管理员",
                role="admin",
                is_active=True,
            )
            session.add(admin)
            session.commit()
            admin_id = admin.id
            print(f"[init_db] Admin user '{admin_username}' created (id={admin.id})")

    except Exception as e:
        session.rollback()
        session.commit()
        print(f"[init_db] Error during seed/migration: {e}")
    finally:
        session.close()

    return admin_id


if __name__ == "__main__":
    init_database()
