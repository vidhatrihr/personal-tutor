from app.main import app


def test_app_metadata() -> None:
    assert app.title == "Personal Tutor API"
    assert app.version == "0.1.0"


def test_openapi_schema_is_available() -> None:
    schema = app.openapi()

    assert "/health" in schema["paths"]
    assert "get" in schema["paths"]["/health"]
