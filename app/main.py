"""FastAPI application entry point."""

import logging
import os
import time

import structlog
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import settings
from .db import Base, engine, get_db
from .routers import auth, users

_START_TIME = time.monotonic()

logging.basicConfig(
    level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(message)s",
)
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
)
logger = structlog.get_logger("fastapi_starter")

# Optional Sentry error-tracking hook when SENTRY_DSN is configured in production.
_sentry_dsn = os.environ.get("SENTRY_DSN")
if _sentry_dsn:  # pragma: no cover
    try:
        import sentry_sdk

        sentry_sdk.init(dsn=_sentry_dsn, traces_sample_rate=0.1)
    except ImportError:
        logger.warning("sentry_sdk_not_installed")

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name, version="0.2.1")
app.include_router(auth.router)
app.include_router(users.router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return a safe 422 without echoing submitted values."""
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]}
                for error in exc.errors()
            ]
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Log unexpected server errors as structured JSON without leaking tracebacks."""
    logger.error("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready", tags=["health"])
def ready(db: Session = Depends(get_db)) -> dict[str, str]:  # noqa: B008
    """Readiness probe verifying database connectivity."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("readiness_probe_failed", error=str(exc))
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ready", "database": "ok"}


@app.get("/metrics", tags=["health"])
def metrics() -> dict[str, object]:
    """Lightweight JSON runtime telemetry endpoint."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": "0.2.1",
        "uptime_sec": round(time.monotonic() - _START_TIME, 2),
        "python_pid": os.getpid(),
    }
