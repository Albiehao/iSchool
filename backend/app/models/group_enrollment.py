"""GroupEnrollment 课程组选课模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint
from app.core.database import Base


def _generate_uuid() -> str:
    return str(uuid.uuid4())


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class GroupEnrollment(Base):
    """用户对课程组的直接选课记录"""
    __tablename__ = "group_enrollments"

    id = Column(String(36), primary_key=True, default=_generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    group_id = Column(String(36), ForeignKey("course_groups.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=_now_utc)

    __table_args__ = (
        UniqueConstraint('user_id', 'group_id', name='uq_user_group_enrollment'),
    )

    def __repr__(self):
        return f"<GroupEnrollment(user_id={self.user_id}, group_id={self.group_id})>"
