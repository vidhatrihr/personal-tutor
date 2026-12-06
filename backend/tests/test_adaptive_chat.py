from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.api.chat import (
    _hint_level,
    _recover_unparsed_arithmetic_response,
    _safe_arithmetic_answer,
)
from app.schemas.chat import TutorResponse
from app.services.llm.groq_service import (
    PARSE_FALLBACK_FEEDBACK,
    GroqError,
    GroqTutorService,
)


def test_hint_level_increases_when_student_is_stuck():
    context = {"previous_hint": 1}
    assert _hint_level(context, "I am stuck") == 2


def test_hint_level_resets_for_new_problem():
    context = {"previous_hint": 4}
    assert _hint_level(context, "Give me another problem") == 0


def test_simple_arithmetic_is_validated_deterministically():
    assert _safe_arithmetic_answer("What is 24 / 6?", "It is 4") is True
    assert _safe_arithmetic_answer("What is 24 / 6?", "It is 5") is False
    assert _safe_arithmetic_answer("What is 24 / 6?", "I don't know") is None


@pytest.mark.asyncio
async def test_groq_response_is_parsed_without_real_api(monkeypatch):
    mock_response = httpx.Response(
        200,
        json={
            "choices": [{
                "message": {
                    "content": '{"response_type":"hint","message":"Think of equal groups.","teaching_approach":"scaffolding","hint_level":1,"question":null,"activity_type":null,"activity_payload":null,"assessment_result":null,"feedback":"Good effort","next_action":"try_again"}'
                }
            }]
        },
    )
    with patch("app.services.llm.groq_service.httpx.AsyncClient") as client_type:
        client = client_type.return_value
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=mock_response)
        monkeypatch.setattr(
            "app.services.llm.groq_service.settings.groq_api_key",
            "test-key",
        )
        result = await GroqTutorService().complete("system", [{"role": "user", "content": "help"}])

    assert result.response_type == "hint"
    assert result.hint_level == 1
    assert result.teaching_approach == "scaffolding"
    payload = client.post.call_args.kwargs["json"]
    assert "json object" in payload["messages"][0]["content"]
    assert "assessment_result" in payload["messages"][0]["content"]


def test_unparsed_model_response_still_acknowledges_a_correct_arithmetic_answer():
    response = TutorResponse(
        message="Let's try again.",
        feedback=PARSE_FALLBACK_FEEDBACK,
    )

    response = _recover_unparsed_arithmetic_response(
        response,
        _safe_arithmetic_answer("What is 6 × 7?", "42"),
    )

    assert response.message == "That's right! You got it. How did you work it out?"
    assert response.feedback == "Your answer is correct."


@pytest.mark.asyncio
async def test_groq_oss_model_uses_json_schema_and_normalizes_payload(monkeypatch):
    mock_response = httpx.Response(
        200,
        json={
            "choices": [{
                "message": {
                    "content": (
                        '{"response_type":"answer","message":"4 groups of 5 make 20.",'
                        '"teaching_approach":"direct instruction","hint_level":"none",'
                        '"competency":"division","question":"What is left over?",'
                        '"activity_type":"None","activity_payload":"None",'
                        '"assessment_result":"None","feedback":"None","next_action":"continue"}'
                    )
                }
            }]
        },
    )
    with patch("app.services.llm.groq_service.httpx.AsyncClient") as client_type:
        client = client_type.return_value
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=mock_response)
        monkeypatch.setattr("app.services.llm.groq_service.settings.groq_api_key", "test-key")
        monkeypatch.setattr("app.services.llm.groq_service.settings.groq_model", "openai/gpt-oss-20b")
        result = await GroqTutorService().complete("system", [{"role": "user", "content": "help"}])

    payload = client.post.call_args.kwargs["json"]
    assert payload["model"] == "openai/gpt-oss-20b"
    assert payload["reasoning_effort"] == "low"
    assert payload["response_format"]["type"] == "json_schema"
    assert result.response_type == "message"
    assert result.teaching_approach == "worked_example"
    assert result.hint_level == 0
    assert result.activity_payload is None
    assert result.assessment_result is None
    assert result.feedback is None


@pytest.mark.asyncio
async def test_groq_retries_json_object_and_surfaces_provider_error(monkeypatch):
    bad_schema_resp = httpx.Response(
        400,
        json={"error": {"code": "invalid_request_error", "message": "json_schema rejected"}},
    )
    ok_resp = httpx.Response(
        200,
        json={
            "choices": [{
                "message": {
                    "content": '{"response_type":"hint","message":"Try counting by 5s.","teaching_approach":"scaffolding","hint_level":1}'
                }
            }]
        },
    )
    with patch("app.services.llm.groq_service.httpx.AsyncClient") as client_type:
        client = client_type.return_value
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(side_effect=[bad_schema_resp, ok_resp])
        monkeypatch.setattr("app.services.llm.groq_service.settings.groq_api_key", "test-key")
        monkeypatch.setattr("app.services.llm.groq_service.settings.groq_model", "openai/gpt-oss-20b")
        result = await GroqTutorService().complete("system", [{"role": "user", "content": "help"}])

    assert client.post.call_count == 2
    assert client.post.call_args_list[1].kwargs["json"]["response_format"] == {"type": "json_object"}
    assert result.message == "Try counting by 5s."

    not_found_resp = httpx.Response(
        404,
        json={"error": {"code": "model_not_found", "message": "The model does not exist"}},
    )
    with patch("app.services.llm.groq_service.httpx.AsyncClient") as client_type:
        client = client_type.return_value
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=not_found_resp)
        monkeypatch.setattr("app.services.llm.groq_service.settings.groq_api_key", "test-key")
        monkeypatch.setattr("app.services.llm.groq_service.settings.groq_model", "llama-3.3-70b-versatile")
        with pytest.raises(GroqError, match="model_not_found: The model does not exist"):
            await GroqTutorService().complete("system", [{"role": "user", "content": "help"}])
