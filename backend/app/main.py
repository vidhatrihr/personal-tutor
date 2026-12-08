from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.achievements import router as achievements_router
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.concepts import router as concepts_router
from app.api.courses import router as courses_router
from app.api.discovery import router as discovery_router
from app.api.mapping import router as mapping_router
from app.api.mastery import router as mastery_router
from app.api.profile import router as profile_router
from app.database import async_session_factory, engine

# Import all models so SQLAlchemy can resolve relationship forward references.
from app.models import __init__ as _models_init  # noqa: F401
from app.settings import settings


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="Personal Tutor API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api")
app.include_router(courses_router, prefix="/api")
app.include_router(concepts_router, prefix="/api")
app.include_router(mastery_router, prefix="/api")
app.include_router(profile_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(discovery_router, prefix="/api")
app.include_router(mapping_router, prefix="/api")
app.include_router(achievements_router, prefix="/api")


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    """Lightweight liveness check with no DB or external network calls."""
    return {"status": "ok"}


@app.get("/health/db", tags=["health"])
async def health_db() -> dict[str, str]:
    """Explicit readiness check verifying PostgreSQL connectivity."""
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        db = "ok"
    except (SQLAlchemyError, OSError, TimeoutError):
        db = "error"
    return {"status": "ok", "db": db}
