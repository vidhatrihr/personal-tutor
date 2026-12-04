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
