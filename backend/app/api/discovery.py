import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import CurrentUser, DatabaseSession
from app.models.achievement import Achievement, RewardEvent, UserAchievement
from app.models.learning_activity_attempt import LearningActivityAttempt
from app.services.llm.groq_service import GroqError, GroqTutorService

router = APIRouter(tags=["student-discovery"])
SEED_DIR = Path(__file__).resolve().parent.parent / "seed"
groq_service = GroqTutorService()


def _load_json(name: str) -> list[dict[str, Any]]:
    with (SEED_DIR / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


ACHIEVEMENTS = [
    ("curious-explorer", "Curious Explorer", "Started exploring a curiosity question and completed the activity.", "🔎", "completed_activity", {"activity_type": "curiosity"}),
    ("independent-solver", "Independent Solver", "Solved or completed a learning task independently.", "💡", "independent_completion", {"activity_type": "any"}),
    ("persistent-problem-solver", "Persistent Problem Solver", "Kept trying and corrected a mistake after another attempt.", "🔁", "corrected_after_attempt", {}),
    ("mathematical-thinker", "Mathematical Thinker", "Used mathematical reasoning in a learning activity.", "∑", "mathematical_activity", {}),
    ("question-champion", "Question Champion", "Asked thoughtful follow-up questions while learning.", "❓", "question_count", {"minimum": 3}),
    ("equipping-scientist", "Equipping Scientist", "Successfully completes an experiment activity.", "🧪", "experiment_completed", {}),
    ("map-navigator", "Map Navigator", "Completed a geographical mapping activity accurately.", "🗺️", "completed_activity", {"activity_type": "mapping"}),
]


async def _ensure_achievements(db: DatabaseSession) -> None:
    for slug, name, description, icon, criteria_type, criteria_config in ACHIEVEMENTS:
        result = await db.execute(select(Achievement).where(Achievement.slug == slug))
        if result.scalar_one_or_none() is None:
            db.add(Achievement(
                slug=slug,
                name=name,
                description=description,
                icon=icon,
                criteria_type=criteria_type,
                criteria_config=criteria_config,
                is_active=True,
            ))
    await db.flush()


async def _award(db: DatabaseSession, user_id: int, slug: str) -> bool:
    await _ensure_achievements(db)
    result = await db.execute(select(Achievement).where(Achievement.slug == slug))
    achievement = result.scalar_one()
    earned = await db.execute(
        select(UserAchievement).where(
            UserAchievement.user_id == user_id,
            UserAchievement.achievement_id == achievement.id,
        )
    )
    if earned.scalar_one_or_none() is not None:
        return False
    db.add(UserAchievement(user_id=user_id, achievement_id=achievement.id))
    return True


async def _award_if_completed(db: DatabaseSession, attempt: LearningActivityAttempt) -> None:
    if not attempt.completed:
        return
    reference = f"{attempt.activity_type}:{attempt.activity_key}:{attempt.id}"
    existing = await db.execute(
        select(RewardEvent).where(
            RewardEvent.user_id == attempt.user_id,
            RewardEvent.activity_reference == reference,
        )
    )
    if existing.scalar_one_or_none() is not None:
        return

    points = 10
    db.add(RewardEvent(
        user_id=attempt.user_id,
        points=points,
        reason=f"Completed {attempt.activity_type} activity",
        activity_reference=reference,
    ))

    if attempt.activity_type == "curiosity":
        await _award(db, attempt.user_id, "curious-explorer")
    if attempt.activity_type == "mapping":
        await _award(db, attempt.user_id, "map-navigator")
    if attempt.response_data.get("independent"):
        await _award(db, attempt.user_id, "independent-solver")
    if attempt.response_data.get("corrected_after_attempt"):
        await _award(db, attempt.user_id, "persistent-problem-solver")
    if attempt.activity_type == "mathematical_activity" or attempt.response_data.get("subject") == "Mathematics":
        await _award(db, attempt.user_id, "mathematical-thinker")
    question_count = attempt.response_data.get("question_count", 0)
    if isinstance(question_count, int) and question_count >= 3:
        await _award(db, attempt.user_id, "question-champion")


class ActivityAttemptCreate(BaseModel):
    activity_type: str = Field(min_length=1, max_length=50)
    activity_key: str = Field(min_length=1, max_length=100)
    response_data: dict[str, Any] = Field(default_factory=dict)
    score: float | None = None
    completed: bool = False
    reflection: str | None = None


class HumanValuesDiscuss(BaseModel):
    scenario_id: str
    response: str
    history: list[dict[str, str]] = Field(default_factory=list)


@router.get("/curiosity")
async def get_curiosity_cards():
    return _load_json("curiosity_cards.json")


@router.get("/human-values/scenarios")
async def get_human_values_scenarios():
    return _load_json("human_values_scenarios.json")


@router.get("/videos/approved")
async def get_approved_videos():
    return [
        video for video in _load_json("approved_videos.json")
        if video.get("review_status") == "approved"
    ]


@router.post("/activity-attempts")
async def save_activity_attempt(
    attempt_in: ActivityAttemptCreate,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    attempt = LearningActivityAttempt(
        user_id=current_user.id,
        activity_type=attempt_in.activity_type,
        activity_key=attempt_in.activity_key,
        response_data=attempt_in.response_data,
        score=attempt_in.score,
        completed=attempt_in.completed,
        reflection=attempt_in.reflection,
    )
    db.add(attempt)
    await db.flush()
    await _award_if_completed(db, attempt)
    await db.commit()
    await db.refresh(attempt)
    return attempt


@router.get("/activity-attempts")
async def list_activity_attempts(
    current_user: CurrentUser,
    db: DatabaseSession,
):
    result = await db.execute(
        select(LearningActivityAttempt)
        .where(LearningActivityAttempt.user_id == current_user.id)
        .order_by(LearningActivityAttempt.created_at.desc())
        .limit(50)
    )
    return result.scalars().all()


@router.post("/human-values/discuss")
async def discuss_human_values(
    request: HumanValuesDiscuss,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    scenario = next(
        (item for item in _load_json("human_values_scenarios.json") if item["id"] == request.scenario_id),
        None,
    )
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found")

    prompt = (
        "You are a reflective Human Values tutor for a Grade 5 student. "
        "Discuss the situation with empathy and perspective-taking. "
        "Do not label the student or declare one morally correct answer. "
        "Ask at least one gentle follow-up question about reasoning, impact, fairness or responsibility."
        f"\nScenario: {scenario['situation']}"
        f"\nValues: {', '.join(scenario['human_values'])}"
    )
    messages = [*request.history[-10:], {"role": "user", "content": request.response}]
    try:
        reply = await groq_service.complete(prompt, messages)
    except GroqError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "message": reply.message,
        "question": reply.question,
        "teaching_approach": reply.teaching_approach,
        "feedback": reply.feedback,
    }
