import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from httpx import AsyncClient
from sqlalchemy import Select
from starlette.requests import Request

from app.api.deps import get_current_user, get_db
from app.main import app
from app.models.achievement import Achievement, RewardEvent, UserAchievement
from app.models.learning_activity_attempt import LearningActivityAttempt
from app.models.learning_observation import LearningObservation
from app.services.mapping import evaluate_map_selection, get_map_activity


class FakeResult:
    def __init__(self, value: Any):
        self.value = value

    def scalar_one_or_none(self):
        return self.value

    def scalar_one(self):
        return self.value

    def scalars(self):
        return self

    def all(self):
        return self.value


class FakeMappingDatabase:
    def __init__(self):
        self.attempts: list[LearningActivityAttempt] = []
        self.observations: list[LearningObservation] = []
        self.achievements: dict[str, Achievement] = {}
        self.user_achievements: list[UserAchievement] = []
        self.reward_events: list[RewardEvent] = []


class FakeMappingSession:
    def __init__(self, db: FakeMappingDatabase):
        self.db = db

    async def execute(self, statement: Select):
        model = statement.column_descriptions[0]["entity"]
        params = statement.compile().params

        if model is LearningActivityAttempt:
            user_id = next(iter(params.values()))
            rows = [a for a in self.db.attempts if a.user_id == user_id]
            if "activity_key_1" in params:
                rows = [a for a in rows if a.activity_key == params["activity_key_1"]]
            return FakeResult(list(reversed(rows)))

        if model is Achievement:
            slug = next(iter(params.values()))
            return FakeResult(self.db.achievements.get(slug))

        if model is UserAchievement:
            vals = list(params.values())
            user_id, achievement_id = vals[0], vals[1]
            match = next(
                (
                    ua
                    for ua in self.db.user_achievements
                    if ua.user_id == user_id and ua.achievement_id == achievement_id
                ),
                None,
            )
            return FakeResult(match)

        if model is RewardEvent:
            vals = list(params.values())
            user_id, ref = vals[0], vals[1]
            match = next(
                (
                    re_item
                    for re_item in self.db.reward_events
                    if re_item.user_id == user_id and re_item.activity_reference == ref
                ),
                None,
            )
            return FakeResult(match)

        raise AssertionError(f"Unexpected model query: {model}")

    def add(self, instance: Any) -> None:
        now = datetime.now(UTC)
        if isinstance(instance, LearningActivityAttempt):
            instance.id = len(self.db.attempts) + 1
            instance.created_at = now
            instance.updated_at = now
            self.db.attempts.append(instance)
        elif isinstance(instance, LearningObservation):
            instance.id = len(self.db.observations) + 1
            instance.created_at = now
            self.db.observations.append(instance)
        elif isinstance(instance, Achievement):
            instance.id = len(self.db.achievements) + 1
            self.db.achievements[instance.slug] = instance
        elif isinstance(instance, UserAchievement):
            instance.id = len(self.db.user_achievements) + 1
            instance.earned_at = now
            self.db.user_achievements.append(instance)
        elif isinstance(instance, RewardEvent):
            instance.id = len(self.db.reward_events) + 1
            instance.created_at = now
            self.db.reward_events.append(instance)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        return None

    async def refresh(self, instance: Any) -> None:
        return None


@pytest.fixture
def mapping_api():
    db = FakeMappingDatabase()
    users = {
        "student-a": SimpleNamespace(id=1, username="student-a", preferred_language="en"),
        "student-b": SimpleNamespace(id=2, username="student-b", preferred_language="en"),
    }

    async def test_db():
        yield FakeMappingSession(db)

    async def test_user(request: Request):
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if token not in users:
            raise HTTPException(status_code=401, detail="Not authenticated")
        return users[token]

    app.dependency_overrides[get_db] = test_db
    app.dependency_overrides[get_current_user] = test_user
    yield db
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user, None)


def auth_headers(token: str = "student-a") -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_static_india_geojson_asset_is_valid():
    repo_root = Path(__file__).resolve().parents[2]
    geojson_path = repo_root / "frontend" / "public" / "maps" / "india-adm1.geojson"
    metadata_path = repo_root / "frontend" / "public" / "maps" / "india-adm1.metadata.json"

    assert geojson_path.exists()
    assert metadata_path.exists()

    geojson = json.loads(geojson_path.read_text(encoding="utf-8"))
    assert geojson["type"] == "FeatureCollection"
    names = {f["properties"]["shapeName"] for f in geojson["features"]}
    assert "Karnataka" in names
    assert "Rajasthan" in names
    assert len(geojson["features"]) == 36


def test_deterministic_map_evaluation_for_region_and_location():
    region_activity = get_map_activity("india-karnataka-region")
    assert region_activity is not None

    correct = evaluate_map_selection(region_activity, selected_region=" karnataka ")
    assert correct["is_correct"] is True
    assert correct["distance_km"] is None

    incorrect = evaluate_map_selection(region_activity, selected_region="Maharashtra")
    assert incorrect["is_correct"] is False

    location_activity = get_map_activity("india-hampi-location")
    assert location_activity is not None

    near = evaluate_map_selection(location_activity, selected_lat=15.35, selected_lng=76.47)
    assert near["is_correct"] is True
    assert near["distance_km"] is not None and near["distance_km"] < 5.0

    far = evaluate_map_selection(location_activity, selected_lat=28.6139, selected_lng=77.2090)
    assert far["is_correct"] is False
    assert far["distance_km"] is not None and far["distance_km"] > 1000.0


async def test_mapping_activities_require_auth_and_return_attribution(
    client: AsyncClient, mapping_api: FakeMappingDatabase
):
    unauth = await client.get("/api/mapping/activities")
    assert unauth.status_code == 401

    res = await client.get("/api/mapping/activities", headers=auth_headers())
    assert res.status_code == 200
    body = res.json()
    assert len(body["activities"]) >= 5
    assert any(a["id"] == "india-karnataka-region" for a in body["activities"])
    assert any(a["activity_type"] == "find_location" for a in body["activities"])
    assert "CC BY 2.5 IN" in body["attribution"]["license"]


async def test_mapping_attempts_evaluate_persist_and_update_progress(
    client: AsyncClient, mapping_api: FakeMappingDatabase
):
    wrong_res = await client.post(
        "/api/mapping/attempts",
        headers=auth_headers(),
        json={
            "activity_id": "india-karnataka-region",
            "selected_region": "Kerala",
            "hints_used": 1,
        },
    )
    assert wrong_res.status_code == 201
    wrong_body = wrong_res.json()
    assert wrong_body["is_correct"] is False
    assert wrong_body["completed"] is False
    assert wrong_body["score"] == 0.0
    assert wrong_body["hints_used"] == 1

    right_res = await client.post(
        "/api/mapping/attempts",
        headers=auth_headers(),
        json={
            "activity_id": "india-karnataka-region",
            "selected_region": "Karnataka",
            "hints_used": 1,
        },
    )
    assert right_res.status_code == 201
    right_body = right_res.json()
    assert right_body["is_correct"] is True
    assert right_body["completed"] is True
    assert right_body["score"] == pytest.approx(0.85)
    assert len(mapping_api.attempts) == 2
    assert len(mapping_api.observations) == 2
    assert mapping_api.attempts[1].response_data["corrected_after_attempt"] is True
    assert any(r.points == 10 for r in mapping_api.reward_events)
    assert "map-navigator" in mapping_api.achievements

    attempts_res = await client.get("/api/mapping/attempts", headers=auth_headers())
    assert attempts_res.status_code == 200
    assert len(attempts_res.json()) == 2

    progress_res = await client.get("/api/mapping/progress", headers=auth_headers())
    assert progress_res.status_code == 200
    progress = progress_res.json()
    assert progress["completed_activities"] == 1
    assert progress["total_attempts"] == 2
    assert progress["correct_attempts"] == 1
    assert "india-karnataka-region" in progress["completed_activity_ids"]
