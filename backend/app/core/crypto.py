"""可逆加密工具（用于三方凭据落库）

与 WebDAV 的 rclone obscure 不同，插件需要把明文密码存起来以便重复登录
三方系统，因此这里用 Fernet 对称加密（cryptography 库，随 python-jose[cryptography]
一并安装）。密钥从环境变量派生：

- 优先 ``PLUGIN_SECRET_KEY``；缺省回退到 ``JWT_SECRET_KEY``
- 生产环境务必显式设置一个高强度密钥，否则更换密钥后旧密文将无法解密

注意：这不是「永不可解」的加密，运维需保护好密钥。
"""
from __future__ import annotations

import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken


def _derive_key() -> bytes:
    secret = (
        os.environ.get("PLUGIN_SECRET_KEY")
        or os.environ.get("JWT_SECRET_KEY")
        or "ischool-dev-secret-key-change-in-production"
    )
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


_fernet = Fernet(_derive_key())


def encrypt(plaintext: str) -> str:
    """加密明文，返回可入库的字符串。空串返回空串。"""
    if not plaintext:
        return ""
    return _fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt(token: str) -> str:
    """解密密文；失败（密钥变更/数据损坏）返回空串。"""
    if not token:
        return ""
    try:
        return _fernet.decrypt(token.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        return ""
