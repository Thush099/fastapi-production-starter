"""FastAPI application entry point."""
import logging
import os

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import settings
from .db import Base, engine, get_db
from .routers import auth, users

logging.basicConfig(
    level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("fastapi_starter")

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name, version="0.2.0")
app.include_router(auth.router)
app.include_router(users.router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return a safe 422 without echoing submitted values.

    FastAPI's default body includes the rejected input, which can make a
    response fail to encode for lone Unicode surrogates and can echo passwords
    back to the client. Keep the field location, message, and error type only.
    """
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]}
                for error in exc.errors()
            ]
        },
    )


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready", tags=["health"])
def ready(db: Session = Depends(get_db)) -> dict[str, str]:  # noqa: B008
    """Readiness probe verifying database connectivity."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("Readiness probe failed: %s", exc)
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ready", "database": "ok"}
