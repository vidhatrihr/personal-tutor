import os

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://tutor:tutor@localhost:5432/tutor")

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.database import async_session_factory, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
async def prepare_database() -> None:
    """Create the test schema for cases that need a live database."""
    await init_db()


@pytest.fixture()
async def client() -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture()
async def clean_users() -> None:
    yield
    async with async_session_factory() as session:
        from sqlalchemy import delete

        from app.models.user import User

        await session.execute(delete(User))
        await session.commit()

