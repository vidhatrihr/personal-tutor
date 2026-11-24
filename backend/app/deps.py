from typing import Annotated

from fastapi import Depends
from sqlalchemy import select

from app.database import async_session_factory
from app.models.user import User


async def get_db():
    async with async_session_factory() as session:
        yield session


async def get_current_user() -> User:
    """Dev-only auth seam.

    Returns (or creates) a hardcoded dev user so protected routes can be
    developed before real JWT authentication is wired up.

    Replace this function with real JWT verification when auth is ready.
    """
    async with async_session_factory() as session:
        result = await session.execute(select(User).where(User.email == "dev@local"))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                email="dev@local",
                username="dev",
                hashed_password=None,
                preferred_language="en",
                level="beginner",
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
        return user


CurrentUser = Annotated[User, Depends(get_current_user)]
