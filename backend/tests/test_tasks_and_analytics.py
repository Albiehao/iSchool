from __future__ import annotations

import os
import tempfile
import unittest
import uuid
from datetime import date, datetime, timedelta


DB_PATH = os.path.join(tempfile.gettempdir(), f"ischool-tests-{uuid.uuid4().hex}.db")
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH}"
os.environ["ISCHOOL_DATA_DIR"] = os.path.join(tempfile.gettempdir(), "ischool-test-data")

from fastapi import HTTPException
from sqlalchemy import inspect, text

from app.core.database import Base, SessionLocal, engine
from app.core.init_db import _migrate_schema
from app.models import *  # noqa: F401,F403
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.models.daily_activity import DailyActivity, DailySubjectActivity
from app.models.daily_task import DailyTask
from app.models.enrollment import CourseEnrollment
from app.models.progress import CourseProgress
from app.models.subject import Subject
from app.models.user import User
from app.services.daily_task_service import (
    apply_task_status,
    resolve_task_binding,
    resolve_task_schedule,
)
from app.services.learning_analytics_service import build_learning_analytics
from app.api.v1.mobile import _save_focus


class DailyTaskServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reproduces an upgrade where users exists but scan_tasks does not.
        User.__table__.create(bind=engine, checkfirst=True)
        session = SessionLocal()
        try:
            migrated, _ = _migrate_schema(session)
            assert migrated is True
        finally:
            session.close()
        Base.metadata.create_all(bind=engine)

        # Reproduces a deployed daily_tasks table created before task_type existed.
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE daily_tasks DROP COLUMN task_type"))
        session = SessionLocal()
        try:
            _migrate_schema(session)
            session.commit()
        finally:
            session.close()
        assert "task_type" in {column["name"] for column in inspect(engine).get_columns("daily_tasks")}

    @classmethod
    def tearDownClass(cls):
        engine.dispose()
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)

    def setUp(self):
        self.db = SessionLocal()
        suffix = uuid.uuid4().hex[:8]
        self.user = User(
            id=str(uuid.uuid4()),
            username=f"user-{suffix}",
            password_hash="test",
            role="user",
            is_active=True,
        )
        self.subject = Subject(id=str(uuid.uuid4()), name=f"数学-{suffix}")
        self.course = Course(
            id=str(uuid.uuid4()),
            name=f"高等数学-{suffix}",
            subject_id=self.subject.id,
            is_deleted=False,
        )
        self.chapter = CourseChapter(
            id=str(uuid.uuid4()),
            course_id=self.course.id,
            name="第一讲",
            file_path=f"/{suffix}/1.mp4",
            file_name="1.mp4",
            duration=1800,
        )
        self.db.add_all([self.user, self.subject, self.course, self.chapter])
        self.db.commit()

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    def test_course_only_and_chapter_bindings(self):
        subject_id, course_id, chapter_id = resolve_task_binding(
            self.db, "video_task", None, self.course.id, None
        )
        self.assertEqual((subject_id, course_id, chapter_id), (self.subject.id, self.course.id, None))

        subject_id, course_id, chapter_id = resolve_task_binding(
            self.db, "video_task", None, None, self.chapter.id
        )
        self.assertEqual((subject_id, course_id, chapter_id), (self.subject.id, self.course.id, self.chapter.id))

        with self.assertRaises(HTTPException) as raised:
            resolve_task_binding(self.db, "video_task", None, None, None)
        self.assertEqual(raised.exception.status_code, 400)

    def test_schedule_and_status_transitions(self):
        start = datetime(2026, 7, 23, 19, 0)
        actual_start, end, minutes = resolve_task_schedule(start, None, 45)
        self.assertEqual(actual_start, start)
        self.assertEqual(end, datetime(2026, 7, 23, 19, 45))
        self.assertEqual(minutes, 45)

        with self.assertRaises(HTTPException):
            resolve_task_schedule(start, start - timedelta(minutes=1), 0)

        task = DailyTask(
            user_id=self.user.id,
            date=date(2026, 7, 23),
            content="复习第一讲",
            task_type="video_task",
            course_id=self.course.id,
            status="未开始",
        )
        apply_task_status(task, "进行中", now=start)
        self.assertEqual(task.actual_start_at, start)
        apply_task_status(task, "已完成", completion_quality="正好", now=start + timedelta(minutes=32))
        self.assertEqual(task.actual_minutes, 32)
        self.assertEqual(task.completion_quality, "正好")
        apply_task_status(task, "未开始", now=start + timedelta(minutes=35))
        self.assertIsNone(task.actual_start_at)
        self.assertIsNone(task.completed_at)

    def test_analytics_avoids_double_counting(self):
        target = date(2026, 7, 23)
        task = DailyTask(
            id=str(uuid.uuid4()),
            user_id=self.user.id,
            date=target,
            content="第一讲",
            task_type="video_task",
            subject_id=self.subject.id,
            course_id=self.course.id,
            chapter_id=self.chapter.id,
            estimated_minutes=45,
            actual_minutes=50,
            planned_end_at=datetime(2026, 7, 23, 20, 0),
            actual_end_at=datetime(2026, 7, 23, 19, 55),
            completed_at=datetime(2026, 7, 23, 19, 55),
            status="已完成",
            completion_quality="正好",
        )
        self.db.add_all([
            task,
            DailyActivity(user_id=self.user.id, date=target, minutes_watched=50, focus_seconds=3600),
            DailySubjectActivity(user_id=self.user.id, subject_id=self.subject.id, date=target, minutes_watched=50),
            CourseEnrollment(user_id=self.user.id, course_id=self.course.id),
            CourseProgress(user_id=self.user.id, course_id=self.course.id, chapter_id=self.chapter.id, is_completed=True),
        ])
        self.db.commit()

        result = build_learning_analytics(self.db, self.user.id, target, target)
        self.assertEqual(result["summary"]["study_minutes"], 60)
        self.assertEqual(result["summary"]["completion_rate"], 100.0)
        self.assertEqual(result["summary"]["on_time_rate"], 100.0)
        self.assertEqual(result["summary"]["completed_chapters"], 1)
        self.assertEqual(result["subjects"][0]["minutes"], 50)

    def test_mobile_focus_sync_is_idempotent(self):
        target = date(2026, 7, 27)
        record_id = str(uuid.uuid4())

        accepted = _save_focus(
            self.db,
            user_id=self.user.id,
            target_date=target,
            focus_seconds=125,
            subject_id=self.subject.id,
            record_id=record_id,
        )
        self.db.commit()
        duplicate = _save_focus(
            self.db,
            user_id=self.user.id,
            target_date=target,
            focus_seconds=125,
            subject_id=self.subject.id,
            record_id=record_id,
        )
        self.db.commit()

        activity = self.db.query(DailyActivity).filter_by(
            user_id=self.user.id,
            date=target,
        ).one()
        subject_activity = self.db.query(DailySubjectActivity).filter_by(
            user_id=self.user.id,
            subject_id=self.subject.id,
            date=target,
        ).one()
        self.assertTrue(accepted)
        self.assertFalse(duplicate)
        self.assertEqual(activity.focus_seconds, 125)
        self.assertEqual(subject_activity.minutes_watched, 2)


if __name__ == "__main__":
    unittest.main()
