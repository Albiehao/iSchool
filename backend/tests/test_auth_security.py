from __future__ import annotations

import os
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone


DB_PATH = os.path.join(tempfile.gettempdir(), f"ischool-auth-tests-{uuid.uuid4().hex}.db")
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH}"
os.environ["ISCHOOL_DATA_DIR"] = os.path.join(tempfile.gettempdir(), "ischool-auth-test-data")

from fastapi import HTTPException

from app.api.v1.auth import _consume_email_code, _require_totp
from app.core.crypto import encrypt
from app.core.database import Base, SessionLocal, engine
from app.models import *  # noqa: F401,F403
from app.models.user import User
from app.models.verification_code import EmailVerificationCode
from app.services import totp_service


class AuthSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    @classmethod
    def tearDownClass(cls):
        engine.dispose()
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)

    def setUp(self):
        self.db = SessionLocal()

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    def test_email_codes_are_isolated_by_purpose_and_expiry(self):
        email = "security@example.com"
        now = datetime.now(timezone.utc)
        self.db.add_all([
            EmailVerificationCode(
                email=email, code="111111", purpose="register",
                expires_at=now + timedelta(minutes=10),
            ),
            EmailVerificationCode(
                email=email, code="222222", purpose="login",
                expires_at=now - timedelta(minutes=1),
            ),
            EmailVerificationCode(
                email=email, code="333333", purpose="login",
                expires_at=now + timedelta(minutes=10),
            ),
        ])
        self.db.commit()

        self.assertIsNone(_consume_email_code(self.db, email, "111111", "login"))
        self.assertIsNone(_consume_email_code(self.db, email, "222222", "login"))
        self.assertIsNotNone(_consume_email_code(self.db, email, "333333", "login"))

    def test_sensitive_operations_require_enabled_valid_totp(self):
        user = User(
            username="security-user",
            password_hash="unused",
            role="user",
            is_active=True,
        )
        with self.assertRaises(HTTPException) as disabled:
            _require_totp(user, "000000")
        self.assertEqual(disabled.exception.status_code, 428)

        secret = totp_service.generate_secret()
        user.totp_enabled = True
        user.totp_secret_encrypted = encrypt(secret)
        with self.assertRaises(HTTPException) as invalid:
            _require_totp(user, "000000")
        self.assertEqual(invalid.exception.status_code, 401)

        valid_code = totp_service._totp_at(secret, datetime.now().timestamp())
        _require_totp(user, valid_code)


if __name__ == "__main__":
    unittest.main()
