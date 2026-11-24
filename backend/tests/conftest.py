import os

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://tutor:tutor@localhost:5432/tutor")

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.database import async_session_factory, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
async def prepare_database() -> None:
    await init_db()


@pytest.fixture()
async def client() -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture(autouse=True)
async def clean_users() -> None:
    yield
    async with async_session_factory() as session:
        from sqlalchemy import delete  # noqa: PLC0415

        from app.models.user import User  # noqa: PLC0415

        await session.execute(delete(User))
        await session.commit()

