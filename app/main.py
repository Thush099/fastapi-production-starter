"""FastAPI application entry point."""
from fastapi import FastAPI

from .config import settings
from .db import Base, engine
from .routers import auth, users

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)
app.include_router(auth.router)
app.include_router(users.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
