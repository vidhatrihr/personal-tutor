import json
import re

import httpx
from pydantic import ValidationError

from app.schemas.chat import TutorResponse
from app.settings import settings


class GroqError(Exception):
    pass


class GroqTutorService:
    endpoint = "https://api.groq.com/openai/v1/chat/completions"

    async def complete(self, system_prompt: str, messages: list[dict]) -> TutorResponse:
        api_key = settings.groq_api_key or settings.llm_api_key
        if not api_key:
            raise GroqError("Groq API key is not configured")

        payload = {
            "model": settings.groq_model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "temperature": 0.4,
            "response_format": {"type": "json_object"},
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.endpoint,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise GroqError("Groq request timed out") from exc
        except httpx.HTTPError as exc:
            raise GroqError("Unable to reach Groq") from exc

        if response.status_code == 429:
            raise GroqError("Groq rate limit reached")
        if response.status_code >= 400:
            raise GroqError(f"Groq provider error ({response.status_code})")

        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise GroqError("Groq returned an invalid model response") from exc

        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.I)
        try:
            data = json.loads(content)
            return TutorResponse.model_validate(data)
        except (json.JSONDecodeError, ValidationError):
            return TutorResponse(
                response_type="question",
                message="Let's slow down and try again. What is the first step you would use?",
                teaching_approach="scaffolding",
                hint_level=1,
                feedback="I could not parse the previous response, so I am giving you a safe guiding question.",
                next_action="continue",
            )
