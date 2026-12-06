import json
import re
from typing import Any

import httpx
from pydantic import ValidationError

from app.schemas.chat import TutorResponse
from app.settings import settings

PARSE_FALLBACK_FEEDBACK = (
    "I could not parse the previous response, so I am giving you a safe guiding question."
)
JSON_RESPONSE_INSTRUCTIONS = """Respond with a json object containing exactly these fields:
response_type, message, teaching_approach, hint_level, competency, question,
activity_type, activity_payload, assessment_result, feedback, next_action.
Use response_type values message, question, hint, assessment, activity, or feedback.
Use teaching_approach values worked_example, socratic_questioning,
concrete_to_abstract, scaffolding, retrieval_practice, or metacognition.
"""

ALLOWED_RESPONSE_TYPES = {
    "message",
    "question",
    "hint",
    "assessment",
    "activity",
    "feedback",
}
ALLOWED_TEACHING_APPROACHES = {
    "worked_example",
    "socratic_questioning",
    "concrete_to_abstract",
    "scaffolding",
    "retrieval_practice",
    "metacognition",
}
TUTOR_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "response_type": {"type": "string", "enum": sorted(ALLOWED_RESPONSE_TYPES)},
        "message": {"type": "string"},
        "teaching_approach": {
            "type": "string",
            "enum": sorted(ALLOWED_TEACHING_APPROACHES),
        },
        "hint_level": {"type": "integer", "minimum": 0, "maximum": 4},
        "competency": {"type": ["string", "null"]},
        "question": {"type": ["string", "null"]},
        "activity_type": {"type": ["string", "null"]},
        "activity_payload": {"type": ["object", "null"], "additionalProperties": True},
        "assessment_result": {"type": ["object", "null"], "additionalProperties": True},
        "feedback": {"type": ["string", "null"]},
        "next_action": {"type": ["string", "null"]},
    },
    "required": [
        "response_type",
        "message",
        "teaching_approach",
        "hint_level",
        "competency",
        "question",
        "activity_type",
        "activity_payload",
        "assessment_result",
        "feedback",
        "next_action",
    ],
    "additionalProperties": False,
}


class GroqError(Exception):
    pass


def _is_reasoning_oss_model(model: str) -> bool:
    return model.strip().lower().startswith("openai/gpt-oss")


def _extract_provider_error(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return ""
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            message = str(error.get("message") or "").strip()
            code = str(error.get("code") or "").strip()
            if message and code:
                return f"{code}: {message}"
            return message or code
    return ""


def _normalize_optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"none", "null", "n/a"}:
        return None
    return text


def _normalize_optional_dict(value: Any) -> dict[str, Any] | None:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped or stripped.lower() in {"none", "null", "n/a"}:
            return None
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None
    return None


def _normalize_tutor_payload(data: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(data)

    raw_type = str(normalized.get("response_type") or "message").strip().lower()
    if raw_type not in ALLOWED_RESPONSE_TYPES:
        raw_type = {
            "answer": "message",
            "explanation": "message",
            "guide": "hint",
        }.get(raw_type, "message")
    normalized["response_type"] = raw_type

    raw_approach = (
        str(normalized.get("teaching_approach") or "scaffolding")
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
    )
    if raw_approach not in ALLOWED_TEACHING_APPROACHES:
        raw_approach = {
            "direct_instruction": "worked_example",
            "direct": "worked_example",
            "socratic": "socratic_questioning",
            "guided_discovery": "socratic_questioning",
        }.get(raw_approach, "scaffolding")
    normalized["teaching_approach"] = raw_approach

    raw_hint = normalized.get("hint_level", 0)
    if isinstance(raw_hint, bool):
        hint_level = 0
    elif isinstance(raw_hint, (int, float)):
        hint_level = int(raw_hint)
    elif isinstance(raw_hint, str):
        digits = re.search(r"-?\d+", raw_hint)
        hint_level = int(digits.group()) if digits else 0
    else:
        hint_level = 0
    normalized["hint_level"] = max(0, min(4, hint_level))

    for field in ("competency", "question", "activity_type", "feedback", "next_action"):
        if field in normalized:
            normalized[field] = _normalize_optional_str(normalized[field])

    for dict_field in ("activity_payload", "assessment_result"):
        if dict_field in normalized:
            normalized[dict_field] = _normalize_optional_dict(normalized[dict_field])

    return normalized


class GroqTutorService:
    endpoint = "https://api.groq.com/openai/v1/chat/completions"

    def _build_payload(
        self,
        *,
        model: str,
        system_prompt: str,
        messages: list[dict],
        response_format: dict[str, Any] | None,
        include_reasoning_effort: bool,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": f"{system_prompt}\n{JSON_RESPONSE_INSTRUCTIONS}",
                },
                *messages,
            ],
            "temperature": 0.4,
        }
        if response_format is not None:
            payload["response_format"] = response_format
        if include_reasoning_effort and _is_reasoning_oss_model(model):
            payload["reasoning_effort"] = "low"
        return payload

    async def _post_completion(
        self,
        client: httpx.AsyncClient,
        api_key: str,
        payload: dict[str, Any],
    ) -> httpx.Response:
        return await client.post(
            self.endpoint,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

    async def complete(self, system_prompt: str, messages: list[dict]) -> TutorResponse:
        raw_key = settings.groq_api_key or settings.llm_api_key or ""
        api_key = raw_key.strip().strip("\"'").strip()
        if not api_key:
            raise GroqError("Groq API key is not configured")

        model = (settings.groq_model or "openai/gpt-oss-20b").strip().strip("\"'").strip()
        is_oss = _is_reasoning_oss_model(model)
        primary_format: dict[str, Any] = (
            {
                "type": "json_schema",
                "json_schema": {
                    "name": "tutor_response",
                    "strict": False,
                    "schema": TUTOR_RESPONSE_SCHEMA,
                },
            }
            if is_oss
            else {"type": "json_object"}
        )

        payload = self._build_payload(
            model=model,
            system_prompt=system_prompt,
            messages=messages,
            response_format=primary_format,
            include_reasoning_effort=is_oss,
        )

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await self._post_completion(client, api_key, payload)
                if response.status_code == 400 and primary_format["type"] == "json_schema":
                    fallback_payload = self._build_payload(
                        model=model,
                        system_prompt=system_prompt,
                        messages=messages,
                        response_format={"type": "json_object"},
                        include_reasoning_effort=False,
                    )
                    response = await self._post_completion(client, api_key, fallback_payload)
                if response.status_code == 400:
                    detail = _extract_provider_error(response).lower()
                    if "json_validate_failed" in detail or "response_format" in detail:
                        plain_payload = self._build_payload(
                            model=model,
                            system_prompt=system_prompt,
                            messages=messages,
                            response_format=None,
                            include_reasoning_effort=False,
                        )
                        response = await self._post_completion(client, api_key, plain_payload)
        except httpx.TimeoutException as exc:
            raise GroqError("Groq request timed out") from exc
        except httpx.HTTPError as exc:
            raise GroqError("Unable to reach Groq") from exc

        if response.status_code == 429:
            raise GroqError("Groq rate limit reached")
        if response.status_code >= 400:
            provider_detail = _extract_provider_error(response)
            suffix = f": {provider_detail}" if provider_detail else ""
            raise GroqError(f"Groq provider error ({response.status_code}){suffix}")

        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise GroqError("Groq returned an invalid model response") from exc

        if not isinstance(content, str):
            raise GroqError("Groq returned an invalid model response")

        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.IGNORECASE)
        try:
            data = json.loads(content)
            if not isinstance(data, dict):
                raise TypeError("Expected JSON object")
            return TutorResponse.model_validate(_normalize_tutor_payload(data))
        except (json.JSONDecodeError, ValidationError, TypeError):
            return TutorResponse(
                response_type="question",
                message="Let's slow down and try again. What is the first step you would use?",
                teaching_approach="scaffolding",
                hint_level=1,
                feedback=PARSE_FALLBACK_FEEDBACK,
                next_action="continue",
            )
