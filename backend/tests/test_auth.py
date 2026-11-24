from httpx import AsyncClient

REGISTER = "/auth/register"
LOGIN = "/auth/login"
ME = "/auth/me"


async def test_register_then_login_and_me(client: AsyncClient) -> None:
    user = {
        "email": "learner@example.com",
        "username": "learner",
        "password": "secret123",
    }

    # Register a new account.
    res = await client.post(REGISTER, json=user)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["email"] == user["email"]
    assert body["username"] == user["username"]
    assert body["id"] is not None

    # Registering the same email again conflicts.
    res = await client.post(REGISTER, json=user)
    assert res.status_code == 409

    # Logging in returns a JWT access token.
    res = await client.post(LOGIN, json={"email": user["email"], "password": user["password"]})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    assert isinstance(token, str) and len(token) > 0

    # Wrong password is rejected.
    res = await client.post(
        LOGIN, json={"email": user["email"], "password": "wrong-password"}
    )
    assert res.status_code == 401

    # The token unlocks the protected /auth/me endpoint.
    res = await client.get(ME, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200, res.text
    assert res.json()["email"] == user["email"]

    # Without a token the protected endpoint is rejected.
    res = await client.get(ME)
    assert res.status_code == 401
