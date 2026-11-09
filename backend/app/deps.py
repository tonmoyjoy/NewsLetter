"""FastAPI dependencies: database session and admin authentication."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status

from app.core.config import settings
from app.core.security import ADMIN_COOKIE, decode_admin_token
from app.db import get_db

__all__ = ["get_db", "require_admin"]

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _allowed_origins() -> set[str]:
    origins = {settings.PUBLIC_BASE_URL}
    if not settings.is_production:
        origins |= {"http://localhost:3000", "http://127.0.0.1:3000"}
    return origins


def require_admin(request: Request) -> dict:
    """Accepts `Authorization: Bearer <jwt>` (scripts) or the httpOnly session cookie (dashboard).

    Cookie auth is ambient, so unsafe methods must also come from our own origin (CSRF guard).
    """
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        payload = decode_admin_token(header[7:].strip())
        if payload:
            return payload
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")

    cookie = request.cookies.get(ADMIN_COOKIE)
    payload = decode_admin_token(cookie) if cookie else None
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")

    if request.method not in _SAFE_METHODS:
        origin = request.headers.get("origin") or ""
        referer = request.headers.get("referer") or ""
        allowed = _allowed_origins()
        if not (origin in allowed or any(referer.startswith(o + "/") for o in allowed)):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Cross-origin request rejected")
    return payload


AdminDep = Depends(require_admin)
