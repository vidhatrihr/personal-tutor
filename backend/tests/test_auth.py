from types import SimpleNamespace

import pytest
from httpx import AsyncClient

from app import deps
from app.api import auth
from app.database import get_db
from app.main import app
from app.security import get_password_hash


@pytest.fixture
def auth_users(monkeypatch: pytest.MonkeyPatch):
    users: dict[str, SimpleNamespace] = {}

    async def get_user_by_email(_session, email: str):
        return users.get(email)

    async def get_user_by_username(_session, username: str):
        return next(
            (user for user in users.values() if user.username == username), None
        )

    async def create_user(_session, user_in):
        user = SimpleNamespace(
            id=len(users) + 1,
            email=user_in.email,
            username=user_in.username,
            hashed_password=get_password_hash(user_in.password),
        )
        users[user.email] = user
        return user

    async def get_test_db():
        yield object()

    monkeypatch.setattr(auth, "get_user_by_email", get_user_by_email)
    monkeypatch.setattr(auth, "get_user_by_username", get_user_by_username)
    monkeypatch.setattr(auth, "create_user", create_user)
    monkeypatch.setattr(deps, "get_user_by_email", get_user_by_email)
    app.dependency_overrides[get_db] = get_test_db
    yield users
    app.dependency_overrides.pop(get_db, None)


async def test_register_login_and_current_user(client: AsyncClient, auth_users) -> None:
    register_response = await client.post(
        "/api/auth/register",
        json={
            "email": "learner@example.com",
            "username": "learner",
            "password": "correct-horse",
        },
    )

    assert register_response.status_code == 201
    assert register_response.json() == {
        "id": 1,
        "email": "learner@example.com",
        "username": "learner",
    }

    login_response = await client.post(
        "/api/auth/login",
        json={"email": "learner@example.com", "password": "correct-horse"},
    )

    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    assert login_response.json()["token_type"] == "bearer"

    me_response = await client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me_response.status_code == 200
    assert me_response.json() == {
        "id": 1,
        "email": "learner@example.com",
        "username": "learner",
    }


async def test_login_rejects_bad_password_and_protected_route_rejects_missing_token(
    client: AsyncClient, auth_users
) -> None:
    await client.post(
        "/api/auth/register",
        json={
            "email": "learner@example.com",
            "username": "learner",
            "password": "correct-horse",
        },
    )

    bad_login = await client.post(
        "/api/auth/login",
        json={"email": "learner@example.com", "password": "wrong-password"},
    )
    missing_token = await client.get("/api/auth/me")

    assert bad_login.status_code == 401
    assert missing_token.status_code == 401

    logout_response = await client.post("/api/auth/logout")
    assert logout_response.status_code == 200
    assert logout_response.json() == {"detail": "Logged out successfully"}
