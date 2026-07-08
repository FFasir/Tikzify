"""Small symmetric encryption helper for storing API keys.

We must be able to decrypt secrets for outbound API calls, so hashing is not
sufficient. We use Fernet (symmetric authenticated encryption) and derive a
stable key from settings.SECRET_KEY.

This is best-effort security: ensure SECRET_KEY is strong and unique per
deployment.
"""

from __future__ import annotations

import base64
import hashlib
from typing import Final

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


_PREFIX: Final[str] = "fernet:v1:"


def _fernet() -> Fernet:
    # Fernet requires a 32-byte urlsafe base64-encoded key.
    # Derive deterministically from SECRET_KEY so we don't need a separate key.
    raw = hashlib.sha256((settings.SECRET_KEY or "").encode("utf-8")).digest()
    key = base64.urlsafe_b64encode(raw)
    return Fernet(key)


def encrypt_secret(plain: str | None) -> str:
    if not plain:
        return ""
    token = _fernet().encrypt(plain.encode("utf-8")).decode("utf-8")
    return _PREFIX + token


def decrypt_secret(stored: str | None) -> str:
    if not stored:
        return ""
    s = str(stored)
    if s.startswith(_PREFIX):
        s = s[len(_PREFIX) :]
    try:
        return _fernet().decrypt(s.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        # Backward compatibility: older DB rows may store plaintext.
        return str(stored)
