#!/usr/bin/env python
"""
migrate_to_pg.py — 将 SQLite 数据迁移到 PostgreSQL

用法:
  1. 确认 ./data/classroom.db 存在（SQLite 数据文件）
  2. 确认 PostgreSQL 已启动并可访问
  3. 执行: python scripts/migrate_to_pg.py

环境变量:
  DATABASE_URL  - PostgreSQL 连接串（默认 postgresql://ischool:ischool123@localhost:5432/ischool）
  SQLITE_PATH   - SQLite 数据库文件路径（默认 ./data/classroom.db）
"""

import os
import sys

# ── 必须先设置 DATABASE_URL，否则 app.core.database 会报错 ──
DEFAULT_PG_URL = "postgresql://ischool:ischool123@localhost:5432/ischool"
os.environ.setdefault("DATABASE_URL", DEFAULT_PG_URL)

# 将 backend 目录加入 path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session as SASession

# ── 导入 App 模块（此时 database.py 会读 DATABASE_URL 连 PG） ──
from app.core.database import Base, engine as pg_engine
from app.models import (
    User, SystemConfig, LocalStorage, WebDAVSource,
    CourseGroupCategory, CourseGroup,
    Subject, CourseCategory,
    Course, CourseFolder, CourseChapter,
    CourseProgress, CourseNote, DailyActivity,
    EmailVerificationCode,
)

# ── SQLite 引擎 ──
SQLITE_PATH = os.environ.get(
    "SQLITE_PATH",
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "..", "data", "classroom.db",
    ),
)
SQLITE_URL = f"sqlite:///{os.path.abspath(SQLITE_PATH)}"
sqlite_engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False})


def table_count(session, model):
    return session.query(model).count()


def migrate_table(sqlite_session, pg_session, model, order_by=None):
    """将一张表从 SQLite 复制到 PostgreSQL，逐行提交以容错"""
    query = sqlite_session.query(model)
    if order_by:
        query = query.order_by(order_by)
    rows = query.all()
    if not rows:
        print(f"  {model.__tablename__}: 0 行 (跳过)")
        return 0

    success = 0
    errors = 0
    for row in rows:
        try:
            sqlite_session.expunge(row)
            merged = pg_session.merge(row)
            pg_session.flush()
            pg_session.commit()
            success += 1
        except Exception as e:
            pg_session.rollback()
            errors += 1
            err_msg = str(e)[:100].replace('\n', ' ')
            print(f"    [跳过] {model.__tablename__} id={getattr(row, 'id', '?')}: {err_msg}")

    status = f"{success} 行"
    if errors:
        status += f" ({errors} 个错误已跳过)"
    print(f"  {model.__tablename__}: {status}")
    return success


def main():
    if not os.path.exists(SQLITE_PATH):
        print(f"[ERROR] SQLite 数据库文件不存在: {SQLITE_PATH}")
        print("请确认路径正确，或设置 SQLITE_PATH 环境变量")
        sys.exit(1)

    print(f"SQLite: {SQLITE_PATH}")
    print(f"PostgreSQL: {os.environ['DATABASE_URL']}")
    print()

    # ── 1. 连接 SQLite ──
    sqlite_session = SASession(bind=sqlite_engine)
    try:
        # 验证 SQLite 可读
        inspector = inspect(sqlite_engine)
        table_names = inspector.get_table_names()
        print(f"SQLite 中的表 ({len(table_names)}): {', '.join(table_names)}")
    except Exception as e:
        print(f"[ERROR] 无法读取 SQLite: {e}")
        sqlite_session.close()
        sys.exit(1)

    print()

    # ── 2. 在 PostgreSQL 上创建所有表 ──
    print("正在 PostgreSQL 上创建表结构...")
    Base.metadata.create_all(bind=pg_engine)
    print("表结构创建完成")
    print()

    # ── 3. 按依赖顺序迁移数据 ──
    pg_session = SASession(bind=pg_engine)
    total = 0
    try:
        print("开始迁移数据...")

        # 3a. 无外键依赖的表
        total += migrate_table(sqlite_session, pg_session, User, User.created_at)
        total += migrate_table(sqlite_session, pg_session, SystemConfig)
        total += migrate_table(sqlite_session, pg_session, LocalStorage)
        total += migrate_table(sqlite_session, pg_session, WebDAVSource)
        total += migrate_table(sqlite_session, pg_session, CourseGroupCategory, CourseGroupCategory.sort_order)
        total += migrate_table(sqlite_session, pg_session, Subject, Subject.sort_order)
        total += migrate_table(sqlite_session, pg_session, CourseCategory, CourseCategory.sort_order)

        # 3b. 依赖 users / categories 的表
        total += migrate_table(sqlite_session, pg_session, CourseGroup, CourseGroup.sort_order)

        # 3c. 依赖 course_groups 的表
        total += migrate_table(sqlite_session, pg_session, Course, Course.sort_order)

        # 3d. 依赖 courses 的表
        total += migrate_table(sqlite_session, pg_session, CourseFolder, CourseFolder.sort_order)
        total += migrate_table(sqlite_session, pg_session, CourseChapter, CourseChapter.sort_order)

        # 3e. 依赖 courses / users / chapters 的表
        total += migrate_table(sqlite_session, pg_session, CourseProgress)
        total += migrate_table(sqlite_session, pg_session, CourseNote)
        total += migrate_table(sqlite_session, pg_session, DailyActivity)

        # 3f. 依赖 users 的表
        total += migrate_table(sqlite_session, pg_session, EmailVerificationCode)

        pg_session.commit()
        print(f"\n迁移完成！共迁移 {total} 行数据到 PostgreSQL")
    except Exception as e:
        pg_session.rollback()
        print(f"[ERROR] 迁移失败: {e}")
        raise
    finally:
        sqlite_session.close()
        pg_session.close()


if __name__ == "__main__":
    main()
