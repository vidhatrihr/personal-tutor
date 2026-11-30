from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import Select
from starlette.requests import Request

from app.api.deps import get_current_user, get_db
from app.main import app
from app.models.learning_observation import LearningObservation
from app.models.student_profile import StudentProfile


class FakeResult:
    def __init__(self, value: Any):
        self.value = value

    def scalar_one_or_none(self):
        return self.value

    def scalars(self):
        return self

    def all(self):
        return self.value


class FakeSession:
    def __init__(self, database: "FakeDatabase"):
        self.database = database

    async def execute(self, statement: Select):
        model = statement.column_descriptions[0]["entity"]
        user_id = next(iter(statement.compile().params.values()))
        if model is StudentProfile:
            return FakeResult(self.database.profiles.get(user_id))
        if model is LearningObservation:
            rows = [
                observation
                for observation in self.database.observations
                if observation.user_id == user_id
            ]
            return FakeResult(rows)
        raise AssertionError(f"Unexpected model query: {model}")

    def add(self, instance: StudentProfile | LearningObservation):
        if isinstance(instance, StudentProfile):
            instance.id = len(self.database.profiles) + 1
            self.database.profiles[instance.user_id] = instance
        else:
            instance.id = len(self.database.observations) + 1
            instance.created_at = datetime.now(UTC)
            self.database.observations.append(instance)

    async def commit(self):
        return None

    async def rollback(self):
        return None

    async def refresh(self, instance: StudentProfile):
        return None


class FakeDatabase:
    def __init__(self):
        self.profiles: dict[int, StudentProfile] = {}
        self.observations: list[LearningObservation] = []


@pytest.fixture
def profile_api(monkeypatch: pytest.MonkeyPatch):
    database = FakeDatabase()
    users = {
        "learner-one": SimpleNamespace(
            id=1, username="learner-one", preferred_language="en"
        ),
        "learner-two": SimpleNamespace(
            id=2, username="learner-two", preferred_language="es"
        ),
    }

    async def test_db():
        yield FakeSession(database)

    async def test_user(request: Request):
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        return users[token]

    app.dependency_overrides[get_db] = test_db
    app.dependency_overrides[get_current_user] = test_user
    yield database
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user, None)


def headers(user: str = "learner-one") -> dict[str, str]:
    return {"Authorization": f"Bearer {user}"}


async def test_profile_is_created_retrieved_and_updated(
    client: AsyncClient, profile_api
) -> None:
    created = await client.get("/api/profile", headers=headers())
    assert created.status_code == 200
    assert created.json()["username"] == "learner-one"
    assert created.json()["grade_level"] is None

    updated = await client.put(
        "/api/profile",
        headers=headers(),
        json={
            "grade_level": "Grade 5",
            "age_band": "10-11",
            "preferred_language": "en",
            "interests": ["space", "art"],
            "learning_goals": ["learn division"],
            "accessibility_preferences": {"captions": True},
        },
    )
    assert updated.status_code == 200
    assert updated.json()["grade_level"] == "Grade 5"
    assert updated.json()["age_band"] == "10-11"
    assert updated.json()["interests"] == ["space", "art"]

    retrieved = await client.get("/api/profile", headers=headers())
    assert retrieved.json()["grade_level"] == "Grade 5"
    assert retrieved.json()["accessibility_preferences"] == {"captions": True}


async def test_profile_updates_are_isolated_to_authenticated_user(
    client: AsyncClient, profile_api
) -> None:
    await client.put(
        "/api/profile",
        headers=headers(),
        json={"grade_level": "Grade 5", "age_band": "10-11"},
    )
    second_profile = await client.get(
        "/api/profile", headers=headers("learner-two")
    )
    assert second_profile.status_code == 200
    assert second_profile.json()["username"] == "learner-two"
    assert second_profile.json()["grade_level"] is None

    await client.put(
        "/api/profile",
        headers=headers("learner-two"),
        json={"grade_level": "Grade 8", "user_id": 1},
    )
    first_profile = await client.get("/api/profile", headers=headers())
    assert first_profile.json()["grade_level"] == "Grade 5"


async def test_learning_observations_are_retrieved_with_summary(
    client: AsyncClient, profile_api: FakeDatabase
) -> None:
    profile_api.observations.extend(
        [
            LearningObservation(
                id=1,
                user_id=1,
                teaching_approach="worked_example",
                evidence_type="answer_accuracy",
                outcome_score=0.9,
                hints_used=1,
                independent_success=True,
                observation_metadata={"task": "division"},
                created_at=datetime.now(UTC),
            ),
            LearningObservation(
                id=2,
                user_id=1,
                teaching_approach="scaffolding",
                evidence_type="hint_usage",
                outcome_score=0.4,
                hints_used=3,
                independent_success=False,
                created_at=datetime.now(UTC),
            ),
            LearningObservation(
                id=3,
                user_id=2,
                teaching_approach="visual_explanation",
                evidence_type="activity_completion",
                outcome_score=1.0,
                hints_used=0,
                independent_success=True,
                created_at=datetime.now(UTC),
            ),
        ]
    )

    response = await client.get(
        "/api/profile/learning-observations", headers=headers()
    )

    assert response.status_code == 200
    body = response.json()
    assert body["summary"] == {
        "observation_count": 2,
        "independent_success_count": 1,
        "average_hints_used": 2.0,
        "teaching_approaches_that_helped": ["worked_example"],
    }
    assert len(body["observations"]) == 2
    assert body["observations"][0]["observation_metadata"] == {"task": "division"}
    assert all(
        item["teaching_approach"] != "visual_explanation"
        for item in body["observations"]
    )
