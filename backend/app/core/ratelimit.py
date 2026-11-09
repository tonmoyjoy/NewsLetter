from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

# Per client IP. Behind Caddy, uvicorn runs with --proxy-headers so this is the real IP.
# Storage is in-memory per API process; fine for one VPS. Point at Redis to share across hosts.
limiter = Limiter(key_func=get_remote_address, enabled=settings.ENV != "test")
