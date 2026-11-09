from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text

from app.core.config import settings
from app.core.logging import RequestContextMiddleware, configure_logging
from app.core.ratelimit import limiter
from app.db import engine
from app.routes import admin, billing, public, tracking

log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    log.info(
        "Starting %s env=%s gemini=%s email=%s billing=%s",
        settings.SITE_NAME,
        settings.ENV,
        settings.gemini_enabled,
        "live" if settings.email_enabled else "dry-run",
        settings.billing_enabled,
    )
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.SITE_NAME} API",
        version="2.0.0",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # Same-origin in production (Caddy) and dev (Next.js rewrites); CORS only for local tools.
    if not settings.is_production:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT"],
            allow_headers=["Content-Type", "Authorization"],
        )
    app.add_middleware(RequestContextMiddleware)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse({"detail": "Internal server error"}, status_code=500)

    @app.get("/health", include_in_schema=False)
    def health():
        return {"status": "ok"}

    @app.get("/health/ready", include_in_schema=False)
    def ready():
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            return JSONResponse({"status": "db_unavailable"}, status_code=503)
        return {"status": "ready"}

    app.include_router(public.router)
    app.include_router(billing.router)
    app.include_router(tracking.router)
    app.include_router(admin.auth_router)
    app.include_router(admin.router)
    return app


app = create_app()
