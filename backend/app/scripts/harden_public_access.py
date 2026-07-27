"""Rotate public-access credentials without breaking encrypted database values."""
from __future__ import annotations

import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken

from app.core.auth import hash_password
from app.core.database import SessionLocal
from app.models.plugin_binding import PluginBinding
from app.models.user import User


def _fernet(secret: str) -> Fernet:
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _rotate_token(token: str, old_cipher: Fernet, new_cipher: Fernet) -> tuple[str, bool]:
    try:
        new_cipher.decrypt(token.encode("utf-8"))
        return token, False
    except InvalidToken:
        plaintext = old_cipher.decrypt(token.encode("utf-8"))
        return new_cipher.encrypt(plaintext).decode("utf-8"), True


def main() -> None:
    old_secret = os.environ.get("OLD_PLUGIN_SECRET_KEY")
    new_secret = os.environ.get("PLUGIN_SECRET_KEY")
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if not old_secret or not new_secret or not admin_password:
        raise RuntimeError(
            "OLD_PLUGIN_SECRET_KEY, PLUGIN_SECRET_KEY and ADMIN_PASSWORD are required"
        )

    old_cipher = _fernet(old_secret)
    new_cipher = _fernet(new_secret)
    db = SessionLocal()
    rotated = 0
    try:
        users = db.query(User).filter(User.totp_secret_encrypted.isnot(None)).all()
        for user in users:
            user.totp_secret_encrypted, changed = _rotate_token(
                user.totp_secret_encrypted, old_cipher, new_cipher
            )
            rotated += int(changed)

        bindings = db.query(PluginBinding).filter(
            PluginBinding.password_encrypted.isnot(None)
        ).all()
        for binding in bindings:
            binding.password_encrypted, changed = _rotate_token(
                binding.password_encrypted, old_cipher, new_cipher
            )
            rotated += int(changed)

        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            raise RuntimeError("admin user does not exist")
        admin.password_hash = hash_password(admin_password)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    print(f"security rotation complete; encrypted values rotated: {rotated}")


if __name__ == "__main__":
    main()
