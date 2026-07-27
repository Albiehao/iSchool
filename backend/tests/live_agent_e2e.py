"""Run a destructive-but-cleaned live Agent API smoke test against Docker."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import SessionLocal
from app.core.auth import hash_password
from app.models.api_key import ApiKey
from app.models.daily_task import DailyTask
from app.models.user import User


RAW_KEY = "ischool-codex-live-e2e-key"
KEY_NAME = "Codex live E2E"
TEST_USERNAME = "codex-live-e2e"
BASE_URL = os.getenv("ISCHOOL_BASE_URL", "http://frontend/api/v1/public").rstrip("/")


def request(method: str, path: str, payload: dict | None = None) -> dict:
    body = json.dumps(payload).encode() if payload is not None else None
    req = Request(
        f"{BASE_URL}{path}",
        data=body,
        method=method,
        headers={"X-API-Key": RAW_KEY, "Content-Type": "application/json"},
    )
    with urlopen(req, timeout=15) as response:
        return json.load(response)


def main() -> None:
    db = SessionLocal()
    task_id = None
    user = None
    try:
        db.query(User).filter(User.username == TEST_USERNAME).delete()
        user = User(
            username=TEST_USERNAME,
            password_hash=hash_password(secrets.token_urlsafe(24)),
            display_name="Codex live E2E",
            role="user",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        db.query(ApiKey).filter(ApiKey.name == KEY_NAME).delete()
        db.add(ApiKey(
            user_id=user.id,
            name=KEY_NAME,
            key_hash=hashlib.sha256(RAW_KEY.encode()).hexdigest(),
            prefix=RAW_KEY[:12],
        ))
        db.commit()

        today = date.today().isoformat()
        created = request("POST", "/tasks", {
            "date": today,
            "content": "Codex Agent E2E smoke test",
            "task_type": "generic",
            "estimated_minutes": 40,
            "planned_start_at": f"{today}T09:00:00",
        })["data"]
        task_id = created["id"]
        assert created["planned_end_at"].endswith("09:40:00")

        started = request("PATCH", f"/tasks/{task_id}", {"status": "进行中"})["data"]
        assert started["status"] == "进行中" and started["actual_start_at"]

        completed = request("PATCH", f"/tasks/{task_id}/complete", {
            "completion_quality": "正好",
            "actual_minutes": 35,
        })["data"]
        assert completed["status"] == "已完成"
        assert completed["actual_minutes"] == 35

        analytics = request("GET", f"/analytics?from={today}&to={today}")["data"]
        assert analytics["summary"]["tasks_completed"] >= 1

        env = os.environ | {"ISCHOOL_API_KEY": RAW_KEY, "ISCHOOL_BASE_URL": BASE_URL}
        cli = subprocess.run(
            [sys.executable, "/backend/ischool_cli.py", "task", "list", "--date", today, "--json"],
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )
        assert task_id in cli.stdout

        request("DELETE", f"/tasks/{task_id}")
        task_id = None
        print(json.dumps({
            "api": "ok",
            "cli": "ok",
            "status_flow": ["未开始", "进行中", "已完成"],
            "planned_end_auto_calculated": True,
            "analytics_completed_tasks": analytics["summary"]["tasks_completed"],
        }, ensure_ascii=False))
    finally:
        if task_id:
            db.query(DailyTask).filter(DailyTask.id == task_id).delete()
        db.query(ApiKey).filter(ApiKey.name == KEY_NAME).delete()
        db.query(User).filter(User.username == TEST_USERNAME).delete()
        db.commit()
        db.close()


if __name__ == "__main__":
    main()
