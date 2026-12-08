from typing import Self
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import SQLAlchemyError

from app import main as main_module
from app.main import app
from app.settings import DEFAULT_CORS_ORIGINS, Settings


def test_app_metadata() -> None:
    assert app.title == "Personal Tutor API"
    assert app.version == "0.1.0"


def test_openapi_schema_is_available() -> None:
    schema = app.openapi()

    assert "/health" in schema["paths"]
    assert "get" in schema["paths"]["/health"]
    assert "/health/db" in schema["paths"]
    assert "get" in schema["paths"]["/health/db"]


async def test_health_endpoint_is_lightweight_and_skips_db() -> None:
    transport = ASGITransport(app=app)
    with patch.object(main_module, "async_session_factory") as mock_session_factory:
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    mock_session_factory.assert_not_called()


async def test_health_db_endpoint_reports_ok_and_error() -> None:
    transport = ASGITransport(app=app)

    class _OkSession:
        async def execute(self, _stmt: object) -> None:
            return None

    class _OkSessionCtx:
        async def __aenter__(self) -> _OkSession:
            return _OkSession()

        async def __aexit__(self, *_args: object) -> None:
            return None

    with patch.object(main_module, "async_session_factory", return_value=_OkSessionCtx()):
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            ok_response = await client.get("/health/db")

    assert ok_response.status_code == 200
    assert ok_response.json() == {"status": "ok", "db": "ok"}

    class _FailingSessionCtx:
        async def __aenter__(self) -> Self:
            raise SQLAlchemyError("db unavailable")

        async def __aexit__(self, *_args: object) -> None:
            return None

    with patch.object(main_module, "async_session_factory", return_value=_FailingSessionCtx()):
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            err_response = await client.get("/health/db")

    assert err_response.status_code == 200
    assert err_response.json() == {"status": "ok", "db": "error"}


def test_student_discovery_routes_are_registered() -> None:
    schema = app.openapi()
    assert "/api/curiosity" in schema["paths"]
    assert "/api/human-values/scenarios" in schema["paths"]
    assert "/api/activity-attempts" in schema["paths"]
    assert "/api/achievements/my" in schema["paths"]
    assert "/api/rewards/summary" in schema["paths"]
    assert "/api/mapping/activities" in schema["paths"]
    assert "/api/mapping/attempts" in schema["paths"]
    assert "/api/mapping/progress" in schema["paths"]
    assert "/api/chat/sessions/{session_id}/images" in schema["paths"]
    assert "patch" in schema["paths"]["/api/chat/sessions/{session_id}"]
    assert "delete" in schema["paths"]["/api/chat/sessions/{session_id}"]


def test_cors_settings_support_json_and_csv_and_default_workers_origin() -> None:
    assert "https://personal-tutor-frontend.vidhatrihr.workers.dev" in DEFAULT_CORS_ORIGINS

    csv_settings = Settings(
        _env_file=None,
        cors_origins="https://personal-tutor-frontend.vidhatrihr.workers.dev/, http://localhost:5173/",
        cors_origin_regex="",
    )
    assert csv_settings.cors_origins == [
        "https://personal-tutor-frontend.vidhatrihr.workers.dev",
        "http://localhost:5173",
    ]
    assert csv_settings.cors_origin_regex is None

    json_settings = Settings(
        _env_file=None,
        cors_origins='["https://personal-tutor-frontend.vidhatrihr.workers.dev/"]',
    )
    assert json_settings.cors_origins == [
        "https://personal-tutor-frontend.vidhatrihr.workers.dev"
    ]


async def test_cors_preflight_allows_deployed_frontend_and_rejects_unknown_origin() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        allowed = await client.options(
            "/api/auth/login",
            headers={
                "Origin": "https://personal-tutor-frontend.vidhatrihr.workers.dev",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert allowed.status_code == 200
        assert (
            allowed.headers["access-control-allow-origin"]
            == "https://personal-tutor-frontend.vidhatrihr.workers.dev"
        )
        assert allowed.headers["access-control-allow-credentials"] == "true"

        preview = await client.options(
            "/api/auth/login",
            headers={
                "Origin": "https://abc123-personal-tutor-frontend.vidhatrihr.workers.dev",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert preview.status_code == 200
        assert (
            preview.headers["access-control-allow-origin"]
            == "https://abc123-personal-tutor-frontend.vidhatrihr.workers.dev"
        )

        disallowed = await client.options(
            "/api/auth/login",
            headers={
                "Origin": "https://evil.workers.dev",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert disallowed.status_code == 400
        assert "access-control-allow-origin" not in disallowed.headers


def test_groq_settings_strip_quotes_and_whitespace() -> None:
    cleaned = Settings(
        _env_file=None,
        groq_api_key='  "gsk_test_123"  ',
        groq_model="  'openai/gpt-oss-20b'  ",
        cloudflare_account_id='  "acct_123"  ',
        cloudflare_api_token="  'cf_tok_456'  ",
        cloudflare_vision_model="  '@cf/meta/llama-3.2-11b-vision-instruct'  ",
    )
    assert cleaned.groq_api_key == "gsk_test_123"
    assert cleaned.groq_model == "openai/gpt-oss-20b"
    assert cleaned.cloudflare_account_id == "acct_123"
    assert cleaned.cloudflare_api_token == "cf_tok_456"
    assert cleaned.cloudflare_vision_model == "@cf/meta/llama-3.2-11b-vision-instruct"

    empty_model = Settings(
        _env_file=None,
        groq_model="   ",
        cloudflare_account_id="   ",
        cloudflare_api_token=' "" ',
        cloudflare_vision_model="   ",
    )
    assert empty_model.groq_model == "openai/gpt-oss-20b"
    assert empty_model.cloudflare_account_id is None
    assert empty_model.cloudflare_api_token is None
    assert empty_model.cloudflare_vision_model == "@cf/meta/llama-3.2-11b-vision-instruct"
