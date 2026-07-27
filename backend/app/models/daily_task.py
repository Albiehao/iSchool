"""DailyTask 每日任务模型"""
import uuid
from datetime import datetime, date
from zoneinfo import ZoneInfo
from sqlalchemy import Column, String, Integer, Float, Date, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.course_chapter import CourseChapter


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _today_utc() -> date:
    return datetime.now(ZoneInfo("Asia/Shanghai")).date()


def _now_utc() -> datetime:
    return datetime.now(ZoneInfo("Asia/Shanghai")).replace(tzinfo=None)


class DailyTask(Base):
    """每日学习任务"""
    __tablename__ = "daily_tasks"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False, default=_today_utc, index=True)

    # 任务基本信息
    task_type = Column(String(20), default="video_task", comment="video_task(课程任务) / generic(普通任务)")
    content = Column(Text, nullable=False, comment="任务内容/名称")
    priority = Column(String(16), default="中", comment="高/中/低")
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    sort_order = Column(Integer, default=0)

    # 关联课程/视频
    course_id = Column(String(36), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True)
    chapter_id = Column(String(36), ForeignKey("course_chapters.id", ondelete="SET NULL"), nullable=True)

    # SQLAlchemy 关系
    subject = relationship("Subject", lazy="joined")
    course = relationship("Course", lazy="joined")
    chapter = relationship("CourseChapter", lazy="joined")

    # 时间
    estimated_minutes = Column(Integer, default=0, comment="预估时长（分钟）")
    actual_minutes = Column(Integer, default=0, comment="实际完成时长（分钟）")
    planned_start_at = Column(DateTime, nullable=True, comment="计划开始时间")
    planned_end_at = Column(DateTime, nullable=True, comment="计划结束时间")
    actual_start_at = Column(DateTime, nullable=True, comment="实际开始时间")
    actual_end_at = Column(DateTime, nullable=True, comment="实际结束时间")

    # 状态
    status = Column(String(16), default="未开始", comment="未开始/进行中/已完成")
    completion_quality = Column(String(16), nullable=True, comment="仓促/正好/轻松")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")

    # 父子任务
    parent_id = Column(String(36), ForeignKey("daily_tasks.id", ondelete="CASCADE"), nullable=True)

    # 备注 & 学习记录
    notes = Column(Text, nullable=True, comment="备注")
    study_record = Column(String(512), nullable=True, comment="学习记录链接")

    created_at = Column(DateTime, default=_now_utc)
    updated_at = Column(DateTime, default=_now_utc, onupdate=_now_utc)

    def __repr__(self):
        return f"<DailyTask(id={self.id}, date={self.date}, content={self.content[:30]})>"
