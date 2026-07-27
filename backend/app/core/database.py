# database.py - SQLAlchemy 2.0 + PostgreSQL
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# 项目根目录: g:\iSchool
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
# 数据目录（用于缩略图 / 截图等，不再存放数据库文件）
DATA_DIR = os.environ.get("ISCHOOL_DATA_DIR") or os.path.join(BASE_DIR, "data")

# PostgreSQL 连接串，必须通过环境变量设置
DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL environment variable is required. "
        "Example: postgresql://ischool:ischool123@postgres:5432/ischool"
    )


class Base(DeclarativeBase):
    pass


engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
