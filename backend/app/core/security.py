"""Password hashing, admin session JWTs and signed, tamper-proof email tokens."""

from __future__ import annotations

import hashlib
import hmac
from datetime import timedelta

import bcrypt
import jwt
from itsdangerous import BadSignature, SignatureExpired, URLSafeSerializer, URLSafeTimedSerializer

from app.core.config import settings
from app.db import utcnow

JWT_ALG = "HS256"
ADMIN_COOKIE = "ss_admin"


# --- Passwords --------------------------------------------------------------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def verify_admin_credentials(email: str, password: str) -> bool:
    if not settings.ADMIN_EMAIL or not settings.ADMIN_PASSWORD_HASH:
        return False
    email_ok = hmac.compare_digest(email.strip().lower(), settings.ADMIN_EMAIL.strip().lower())
    # Always run bcrypt so response time doesn't reveal whether the email matched.
    password_ok = verify_password(password, settings.ADMIN_PASSWORD_HASH)
    return email_ok and password_ok


# --- Admin session ------------------------------------------------------------
def create_admin_token() -> str:
    now = utcnow()
    payload = {
        "sub": settings.ADMIN_EMAIL.lower(),
        "role": "admin",
        "iat": now,
        "exp": now + timedelta(hours=settings.ADMIN_SESSION_HOURS),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALG)


def decode_admin_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[JWT_ALG])
    except jwt.PyJWTError:
        return None
    if payload.get("role") != "admin" or payload.get("sub") != settings.ADMIN_EMAIL.lower():
        return None
    return payload


# --- Signed email tokens -----------------------------------------------------------
# Each purpose has its own salt, so a token minted for one purpose is useless for another.
CONFIRM_MAX_AGE = 7 * 24 * 3600


def _timed(salt: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.SECRET_KEY, salt=salt)


def _plain(salt: str) -> URLSafeSerializer:
    return URLSafeSerializer(settings.SECRET_KEY, salt=salt)


def make_confirm_token(subscriber_id: int) -> str:
    return _timed("confirm").dumps(subscriber_id)


def read_confirm_token(token: str) -> int | None:
    try:
        return int(_timed("confirm").loads(token, max_age=CONFIRM_MAX_AGE))
    except (BadSignature, SignatureExpired, ValueError, TypeError):
        return None


def make_manage_token(subscriber_id: int) -> str:
    """Long-lived token for unsubscribe / preferences / billing portal links in emails."""
    return _plain("manage").dumps(subscriber_id)


def read_manage_token(token: str) -> int | None:
    try:
        return int(_plain("manage").loads(token))
    except (BadSignature, ValueError, TypeError):
        return None


def make_tracking_token(delivery_id: int) -> str:
    return _plain("track").dumps(delivery_id)


def read_tracking_token(token: str) -> int | None:
    try:
        return int(_plain("track").loads(token))
    except (BadSignature, ValueError, TypeError):
        return None


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
