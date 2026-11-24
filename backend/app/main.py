from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.chat import router as chat_router
from app.api.concepts import router as concepts_router
from app.api.courses import router as courses_router
from app.api.mastery import router as mastery_router
from app.database import async_session_factory, Base
from app.settings import settings

# Import all models so SQLAlchemy can resolve relationship forward references.
from app.models import __init__ as _models_init  # noqa: F401

app = FastAPI(title="Personal Tutor API", version="0.1.0")

def _async_database_url(connection_string: str) -> URL:
    url = make_url(connection_string)
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+asyncpg")

    if url.drivername == "postgresql+asyncpg":
        query = dict(url.query)
        sslmode = query.pop("sslmode", None)
        query.pop("channel_binding", None)
        if sslmode is not None:
            query.setdefault("ssl", sslmode)
        url = url.set(query=query)

    return url


engine = create_async_engine(
    _async_database_url(settings.database_connection_url),
    pool_pre_ping=True,
)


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
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(courses_router, prefix="/api")
app.include_router(concepts_router, prefix="/api")
app.include_router(mastery_router, prefix="/api")
app.include_router(chat_router, prefix="/api")


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        db = "ok"
    except Exception:
        db = "error"
    return {"status": "ok", "db": db}
