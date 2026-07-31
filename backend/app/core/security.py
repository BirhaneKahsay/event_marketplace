"""Password hashing, JWT access tokens, and refresh-token primitives.

Security choices:
  * bcrypt for password hashing (adaptive cost, industry standard).
  * Access tokens are short-lived JWTs (default 15 min) — theft window is
    small and they carry no server-side revocation cost.
  * Refresh tokens are opaque random strings, NEVER JWTs. Only their
    SHA-256 hash is persisted (see RefreshToken model), so a DB leak alone
    cannot be replayed. They are long (32 bytes of entropy) and rotated
    on every use.
"""
import hashlib
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

_PASSWORD_MIN_LENGTH = 10


class WeakPasswordError(ValueError):
    pass


def validate_password_strength(password: str) -> None:
    """Enforced server-side regardless of what client-side validation
    exists — never trust the frontend for security invariants."""
    if len(password) < _PASSWORD_MIN_LENGTH:
        raise WeakPasswordError(f"Password must be at least {_PASSWORD_MIN_LENGTH} characters")
    if not re.search(r"[A-Z]", password):
        raise WeakPasswordError("Password must contain an uppercase letter")
    if not re.search(r"[a-z]", password):
        raise WeakPasswordError("Password must contain a lowercase letter")
    if not re.search(r"\d", password):
        raise WeakPasswordError("Password must contain a digit")


def hash_password(plain: str) -> str:
    validate_password_strength(plain)
    return pwd_context.hash(plain[:72])


def verify_password(plain: str, hashed: str) -> bool:
    validate_password_strength(plain)
    return pwd_context.verify(plain[:72], hashed)


def create_access_token(*, subject: uuid.UUID, extra_claims: dict | None = None) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(subject),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise ValueError("Invalid or expired token") from exc
    if payload.get("type") != "access":
        raise ValueError("Wrong token type")
    return payload


def generate_refresh_token() -> tuple[str, str]:
    """Returns (raw_token_to_send_to_client, sha256_hash_to_persist)."""
    raw = secrets.token_urlsafe(48)
    return raw, hash_refresh_token(raw)


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
