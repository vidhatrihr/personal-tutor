import io
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import Select
from starlette.requests import Request

from app.api.deps import get_current_user, get_db
from app.main import app
from app.models.chat_session import ChatSession
from app.models.concept import Concept
from app.models.learning_observation import LearningObservation
from app.models.message import Message
from app.models.student_profile import StudentProfile
from app.services.vision import (
    MAX_IMAGE_BYTES,
    CloudflareVisionError,
    CloudflareVisionService,
    ImageValidationError,
    VisionAnalysis,
    prepare_image_bytes,
)


def make_image_bytes(
    fmt: str = "PNG",
    size: tuple[int, int] = (120, 80),
    color: tuple[int, int, int] = (60, 110, 80),
) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format=fmt)
    return buf.getvalue()


class FakeResult:
    def __init__(self, value: Any):
        self.value = value

    def scalar_one_or_none(self):
        return self.value

    def scalars(self):
        return self

    def all(self):
        return self.value


class FakeChatVisionDb:
    def __init__(self):
        self.sessions: dict[int, ChatSession] = {
            10: ChatSession(
                id=10,
                user_id=1,
                course_id=1,
                title=None,
                is_archived=False,
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            ),
            20: ChatSession(
                id=20,
                user_id=2,
                course_id=1,
                title="Other user session",
                is_archived=False,
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            ),
        }
        self.messages: list[Message] = []
        self.observations: list[LearningObservation] = []
        self.concepts: list[Concept] = [
            Concept(
                id=1,
                course_id=1,
                slug="division-equal-grouping",
                name="Division as equal grouping",
                description="Share objects into equal groups.",
                learning_objective="Share objects into equal groups.",
                difficulty=1,
                order_index=1,
            )
        ]


class FakeChatVisionSession:
    def __init__(self, db: FakeChatVisionDb):
        self.db = db

    async def execute(self, statement: Select):
        cols = statement.column_descriptions
        model = cols[0]["entity"]
        params = statement.compile().params

        if model is ChatSession:
            vals = list(params.values())
            session_id, user_id = vals[0], vals[1]
            sess = self.db.sessions.get(session_id)
            if sess and sess.user_id == user_id:
                return FakeResult(sess)
            return FakeResult(None)

        if model is StudentProfile:
            return FakeResult(
                StudentProfile(
                    id=1,
                    user_id=1,
                    grade_level="5",
                    age_band="10-11",
                    interests=[],
                    learning_goals=[],
                    accessibility_preferences={},
                )
            )

        if model is Concept:
            if len(params) >= 2:
                return FakeResult(self.db.concepts[0])
            return FakeResult(self.db.concepts)

        if model is LearningObservation:
            return FakeResult([])

        if model is Message:
            return FakeResult(list(reversed(self.db.messages)))

        # Joins like Mastery/Concept or Misconception/Concept
        return FakeResult([])

    def add(self, instance: Any) -> None:
        now = datetime.now(UTC)
        if isinstance(instance, Message):
            instance.id = len(self.db.messages) + 1
            instance.created_at = now
            self.db.messages.append(instance)
        elif isinstance(instance, LearningObservation):
            instance.id = len(self.db.observations) + 1
            instance.created_at = now
            self.db.observations.append(instance)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None

    async def refresh(self, instance: Any) -> None:
        return None


@pytest.fixture
def vision_chat_api():
    db = FakeChatVisionDb()
    users = {
        "student-one": SimpleNamespace(id=1, username="student-one", preferred_language="en"),
        "student-two": SimpleNamespace(id=2, username="student-two", preferred_language="en"),
    }

    async def test_db():
        yield FakeChatVisionSession(db)

    async def test_user(request: Request):
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        return users[token]

    app.dependency_overrides[get_db] = test_db
    app.dependency_overrides[get_current_user] = test_user
    yield db
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user, None)


def headers(token: str = "student-one") -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_prepare_image_bytes_validates_formats_sizes_and_resizes():
    png_bytes = make_image_bytes("PNG", (2000, 1000))
    processed, meta = prepare_image_bytes(png_bytes, "image/png")
    assert meta["original_format"] == "PNG"
    assert meta["resized"] is True
    assert max(meta["processed_width"], meta["processed_height"]) == 1280
    assert len(processed) > 0

    webp_bytes = make_image_bytes("WEBP", (200, 200))
    _, webp_meta = prepare_image_bytes(webp_bytes, "image/webp")
    assert webp_meta["original_format"] == "WEBP"

    with pytest.raises(ImageValidationError) as oversized:
        prepare_image_bytes(b"x" * (MAX_IMAGE_BYTES + 1), "image/jpeg")
    assert oversized.value.status_code == 413

    with pytest.raises(ImageValidationError) as bad_type:
        prepare_image_bytes(b"<svg></svg>", "image/svg+xml")
    assert bad_type.value.status_code == 415

    with pytest.raises(ImageValidationError) as corrupted:
        prepare_image_bytes(b"not-a-real-image", "image/jpeg")
    assert corrupted.value.status_code == 400


@pytest.mark.asyncio
async def test_cloudflare_vision_service_parses_structured_json_without_real_api(monkeypatch):
    mock_response = httpx.Response(
        200,
        json={
            "success": True,
            "result": {
                "response": '{"image_description":"Handwritten division work for 84 divided by 4","visible_text":"84 / 4 = ?; 84 - 20","detected_subject":"Mathematics","possible_topic":"Division","observations":["Student subtracted 20 from 84"],"uncertainty":"Final quotient digit is faint"}'
            },
        },
    )
    with patch("app.services.vision.cloudflare_vision.httpx.AsyncClient") as client_type:
        client = client_type.return_value
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=mock_response)
        monkeypatch.setattr("app.services.vision.cloudflare_vision.settings.cloudflare_account_id", "acct-123")
        monkeypatch.setattr("app.services.vision.cloudflare_vision.settings.cloudflare_api_token", "tok-abc")

        analysis = await CloudflareVisionService().analyze_image(
            make_image_bytes("JPEG"),
            student_question="Did I start this right?",
        )

    assert analysis.detected_subject == "Mathematics"
    assert "subtracted 20" in analysis.observations[0]
    assert "faint" in analysis.uncertainty
    call_url = client.post.call_args.args[0]
    assert call_url == "https://api.cloudflare.com/client/v4/accounts/acct-123/ai/run/@cf/meta/llama-3.2-11b-vision-instruct"
    payload = client.post.call_args.kwargs["json"]
    assert isinstance(payload["image"], list)
    assert "Did I start this right?" in payload["prompt"]


@pytest.mark.asyncio
async def test_cloudflare_vision_handles_failures_and_license_error(monkeypatch):
    monkeypatch.setattr("app.services.vision.cloudflare_vision.settings.cloudflare_account_id", "acct-123")
    monkeypatch.setattr("app.services.vision.cloudflare_vision.settings.cloudflare_api_token", "tok-abc")

    license_response = httpx.Response(
        400,
        json={"success": False, "errors": [{"message": "Please agree to the Meta license first"}]},
    )
    with patch("app.services.vision.cloudflare_vision.httpx.AsyncClient") as client_type:
        client = client_type.return_value
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=license_response)

        with pytest.raises(CloudflareVisionError, match="license acceptance"):
            await CloudflareVisionService().analyze_image(make_image_bytes("PNG"))
        assert client.post.call_count == 1  # Never silently agrees to license


async def test_upload_image_enforces_ownership_and_validation(
    client: AsyncClient, vision_chat_api: FakeChatVisionDb
):
    img_bytes = make_image_bytes("JPEG")

    not_owner = await client.post(
        "/api/chat/sessions/20/images",
        headers=headers("student-one"),
        files={"file": ("work.jpg", img_bytes, "image/jpeg")},
    )
    assert not_owner.status_code == 404

    invalid_img = await client.post(
        "/api/chat/sessions/10/images",
        headers=headers("student-one"),
        files={"file": ("fake.jpg", b"not-an-image", "image/jpeg")},
    )
    assert invalid_img.status_code == 400

    oversized_img = await client.post(
        "/api/chat/sessions/10/images",
        headers=headers("student-one"),
        files={"file": ("huge.jpg", b"a" * (MAX_IMAGE_BYTES + 10), "image/jpeg")},
    )
    assert oversized_img.status_code == 413


async def test_upload_image_calls_vision_then_groq_and_persists_without_raw_image(
    client: AsyncClient, vision_chat_api: FakeChatVisionDb, monkeypatch: pytest.MonkeyPatch
):
    vision_result = VisionAnalysis(
        image_description="Handwritten division steps for 84 divided by 4.",
        visible_text="84 / 4, subtracted 20",
        detected_subject="Mathematics",
        possible_topic="Division as equal grouping",
        observations=["Student subtracted 20 from 84 first."],
        uncertainty="",
    )
    analyze_mock = AsyncMock(return_value=vision_result)
    monkeypatch.setattr("app.api.chat.vision_service.analyze_image", analyze_mock)

    groq_reply_json = (
        '{"response_type":"question",'
        '"message":"I can see how you tried to divide the number. Can you explain why you subtracted 20 at this step?",'
        '"teaching_approach":"socratic_questioning",'
        '"hint_level":0,'
        '"competency":"Division as equal grouping",'
        '"question":"Can you explain why you subtracted 20 at this step?",'
        '"activity_type":null,'
        '"activity_payload":null,'
        '"assessment_result":null,'
        '"feedback":"Good start showing your steps.",'
        '"next_action":"continue"}'
    )
    groq_http = httpx.Response(
        200,
        json={"choices": [{"message": {"content": groq_reply_json}}]},
    )

    with patch("app.services.llm.groq_service.httpx.AsyncClient") as groq_client_type:
        groq_client = groq_client_type.return_value
        groq_client.__aenter__ = AsyncMock(return_value=groq_client)
        groq_client.__aexit__ = AsyncMock(return_value=None)
        groq_client.post = AsyncMock(return_value=groq_http)
        monkeypatch.setattr("app.services.llm.groq_service.settings.groq_api_key", "test-groq-key")

        res = await client.post(
            "/api/chat/sessions/10/images",
            headers=headers("student-one"),
            files={"file": ("notebook.png", make_image_bytes("PNG"), "image/png")},
            data={"message": "Is my division step right?"},
        )

    assert res.status_code == 201
    body = res.json()
    assert body["vision_analysis"]["detected_subject"] == "Mathematics"
    assert "subtracted 20" in body["assistant_message"]["content"]
    assert body["user_message"]["response_metadata"]["has_image"] is True
    assert "raw" not in str(body["user_message"]["response_metadata"]).lower()

    # Groq received the visual interpretation in its prompt
    groq_payload = groq_client.post.call_args.kwargs["json"]
    assert "Handwritten division steps" in groq_payload["messages"][0]["content"]
    assert len(vision_chat_api.messages) == 2
    assert len(vision_chat_api.observations) == 1


async def test_upload_image_returns_502_when_cloudflare_fails(
    client: AsyncClient, vision_chat_api: FakeChatVisionDb, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(
        "app.api.chat.vision_service.analyze_image",
        AsyncMock(side_effect=CloudflareVisionError("Cloudflare Vision request timed out")),
    )
    res = await client.post(
        "/api/chat/sessions/10/images",
        headers=headers("student-one"),
        files={"file": ("notebook.png", make_image_bytes("PNG"), "image/png")},
    )
    assert res.status_code == 502
    assert "timed out" in res.json()["detail"].lower()
