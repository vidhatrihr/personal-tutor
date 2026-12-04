from app.main import app


def test_app_metadata() -> None:
    assert app.title == "Personal Tutor API"
    assert app.version == "0.1.0"


def test_openapi_schema_is_available() -> None:
    schema = app.openapi()

    assert "/health" in schema["paths"]
    assert "get" in schema["paths"]["/health"]


def test_student_discovery_routes_are_registered() -> None:
    schema = app.openapi()
    assert "/api/curiosity" in schema["paths"]
    assert "/api/human-values/scenarios" in schema["paths"]
    assert "/api/activity-attempts" in schema["paths"]
    assert "/api/achievements/my" in schema["paths"]
    assert "/api/rewards/summary" in schema["paths"]
    assert "patch" in schema["paths"]["/api/chat/sessions/{session_id}"]
    assert "delete" in schema["paths"]["/api/chat/sessions/{session_id}"]
