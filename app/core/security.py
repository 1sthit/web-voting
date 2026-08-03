"""
Password hashing (Argon2) & signed session cookie helpers.

Per CLAUDE.md:
- passwords must be hashed with Argon2, never stored plain
- SECRET_KEY must never be exposed to clients or logs
- session auth (not JWT) — signed HttpOnly cookies via itsdangerous
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import settings

_hasher = PasswordHasher()
_serializer = URLSafeTimedSerializer(settings.SECRET_KEY, salt="wvc-session")


def hash_password(raw: str) -> str:
    return _hasher.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, raw)
    except (VerifyMismatchError, InvalidHashError):
        return False


def create_session_token(user_id: str) -> str:
    """Return a signed token containing the user id."""
    payload = {"sub": user_id}
    return _serializer.dumps(payload)


def read_session_token(token: str) -> Optional[str]:
    """Validate token and return the user id, or None."""
    try:
        payload = _serializer.loads(token, max_age=settings.SESSION_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    return payload.get("sub")


def session_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(seconds=settings.SESSION_MAX_AGE)
