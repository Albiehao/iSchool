"""扫描任务模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, Text
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class ScanTask(Base):
    """通用任务记录（扫描/雪碧图等）"""
    __tablename__ = "scan_tasks"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    status = Column(String(20), default="pending", index=True)  # pending / running / completed / failed
    progress = Column(Integer, default=0)  # 0-100
    message = Column(String(500), default="")
    task_type = Column(String(30), default="scan", index=True)  # scan / sprite / thumbnail
    scan_type = Column(String(20), default="folder", index=True)  # folder / course_group / full (遗留,仅 scan 任务用)
    target_id = Column(String(36), nullable=True)  # course_group_id / course_id / chapter_id
    target_name = Column(String(255), nullable=True)
    task_params = Column(String(1000), nullable=True)  # JSON 参数，通用任务使用
    target_id = Column(String(36), nullable=True)  # course_group_id 当 scan_type=course_group
    target_name = Column(String(255), nullable=True)  # 冗余：目标名称（课程组名等）
    folder_path = Column(String(500), nullable=True)
    total_files = Column(Integer, default=0)
    scanned_files = Column(Integer, default=0)
    new_added = Column(Integer, default=0)
    updated = Column(Integer, default=0)
    deleted = Column(Integer, default=0)
    errors = Column(Text, default="")  # 每个错误一行
    scan_phase = Column(String(20), default="")  # discovery / media / done
    thread_progress = Column(Text, default="")  # JSON: [{"id":0,"current":5,"total":20,"courses":"..."},...]
    created_at = Column(DateTime, default=_now_utc)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<ScanTask(id={self.id}, status={self.status}, progress={self.progress})>"
