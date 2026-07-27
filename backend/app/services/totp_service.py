"""RFC 6238 TOTP helpers and local QR-code generation."""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import secrets
import struct
import time
from urllib.parse import quote, urlencode

import qrcode
from qrcode.image.svg import SvgPathImage


ISSUER = "iSchool"
PERIOD_SECONDS = 30
DIGITS = 6


def generate_secret() -> str:
    return base64.b32encode(os.urandom(20)).decode("ascii").rstrip("=")


def build_provisioning_uri(secret: str, account_name: str) -> str:
    label = quote(f"{ISSUER}:{account_name}", safe="")
    params = urlencode({
        "secret": secret,
        "issuer": ISSUER,
        "algorithm": "SHA1",
        "digits": DIGITS,
        "period": PERIOD_SECONDS,
    })
    return f"otpauth://totp/{label}?{params}"


def qr_data_url(value: str) -> str:
    image = qrcode.make(value, image_factory=SvgPathImage, box_size=7, border=2)
    buffer = io.BytesIO()
    image.save(buffer)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def provisioning_qr_data_url(uri: str) -> str:
    return qr_data_url(uri)


def _decode_secret(secret: str) -> bytes:
    padding = "=" * ((8 - len(secret) % 8) % 8)
    return base64.b32decode(secret + padding, casefold=True)


def _totp_at(secret: str, timestamp: float) -> str:
    counter = int(timestamp // PERIOD_SECONDS)
    digest = hmac.new(
        _decode_secret(secret),
        struct.pack(">Q", counter),
        hashlib.sha1,
    ).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(value % (10 ** DIGITS)).zfill(DIGITS)


def verify_totp(secret: str, code: str, valid_window: int = 1) -> bool:
    normalized = "".join(ch for ch in (code or "") if ch.isdigit())
    if len(normalized) != DIGITS:
        return False
    now = time.time()
    return any(
        hmac.compare_digest(_totp_at(secret, now + offset * PERIOD_SECONDS), normalized)
        for offset in range(-valid_window, valid_window + 1)
    )


def generate_recovery_codes(count: int = 8) -> list[str]:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return [
        "".join(secrets.choice(alphabet) for _ in range(4))
        + "-"
        + "".join(secrets.choice(alphabet) for _ in range(4))
        for _ in range(count)
    ]


def hash_recovery_code(code: str) -> str:
    normalized = (code or "").replace("-", "").replace(" ", "").upper()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def serialize_recovery_codes(codes: list[str]) -> str:
    return json.dumps([hash_recovery_code(code) for code in codes])


def consume_recovery_code(serialized: str | None, code: str) -> tuple[bool, str | None]:
    if not serialized:
        return False, serialized
    try:
        hashes = json.loads(serialized)
    except (TypeError, json.JSONDecodeError):
        return False, serialized
    candidate = hash_recovery_code(code)
    for index, stored in enumerate(hashes):
        if hmac.compare_digest(stored, candidate):
            hashes.pop(index)
            return True, json.dumps(hashes)
    return False, serialized
