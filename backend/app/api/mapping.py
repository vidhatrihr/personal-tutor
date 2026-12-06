from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DatabaseSession
from app.api.discovery import _award_if_completed
from app.models.learning_activity_attempt import LearningActivityAttempt
from app.models.learning_observation import LearningObservation
from app.schemas.mapping import (
    MapActivitiesResponse,
    MapAttemptCreate,
    MapAttemptOut,
    MapCompetencyProgressOut,
)
from app.services.mapping import (
    METADATA_ATTRIBUTION,
    compute_attempt_score,
    evaluate_map_selection,
    get_map_activity,
    load_map_activities,
)

router = APIRouter(prefix="/mapping", tags=["mapping"])


@router.get("/activities", response_model=MapActivitiesResponse)
async def list_map_activities(_: CurrentUser):
    return MapActivitiesResponse(
        activities=load_map_activities(),
        attribution=METADATA_ATTRIBUTION,
    )


@router.post(
    "/attempts",
    response_model=MapAttemptOut,
    status_code=status.HTTP_201_CREATED,
)
async def submit_map_attempt(
    attempt_in: MapAttemptCreate,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    activity = get_map_activity(attempt_in.activity_id)
    if activity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Map activity not found",
        )

    coord = attempt_in.selected_coordinate
    try:
        evaluation = evaluate_map_selection(
            activity,
            selected_region=attempt_in.selected_region,
            selected_lat=coord.lat if coord else None,
            selected_lng=coord.lng if coord else None,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    is_correct = bool(evaluation["is_correct"])
    completed = attempt_in.completed if attempt_in.completed is not None else is_correct
    score = compute_attempt_score(is_correct, attempt_in.hints_used)
    coord_dict = {"lat": coord.lat, "lng": coord.lng} if coord else None

    prior_result = await db.execute(
        select(LearningActivityAttempt).where(
            LearningActivityAttempt.user_id == current_user.id,
            LearningActivityAttempt.activity_type == "mapping",
            LearningActivityAttempt.activity_key == activity["id"],
        )
    )
    prior_attempts = prior_result.scalars().all()
    corrected_after_attempt = bool(
        is_correct
        and any(not bool(item.response_data.get("is_correct")) for item in prior_attempts)
    )

    attempt = LearningActivityAttempt(
        user_id=current_user.id,
        activity_type="mapping",
        activity_key=activity["id"],
        response_data={
            "activity_subtype": activity["activity_type"],
            "competency": activity["competency"],
            "selected_region": attempt_in.selected_region,
            "selected_coordinate": coord_dict,
            "hints_used": attempt_in.hints_used,
            "is_correct": is_correct,
            "distance_km": evaluation["distance_km"],
            "independent": bool(is_correct and attempt_in.hints_used == 0),
            "corrected_after_attempt": corrected_after_attempt,
        },
        score=score,
        completed=completed,
        reflection=evaluation["feedback"],
    )
    db.add(attempt)
    await db.flush()

    await _award_if_completed(db, attempt)

    db.add(
        LearningObservation(
            user_id=current_user.id,
            teaching_approach="practical_activity",
            evidence_type="activity_completion" if completed else "answer_accuracy",
            outcome_score=score,
            hints_used=attempt_in.hints_used,
            independent_success=bool(is_correct and attempt_in.hints_used == 0),
            helpfulness_feedback=evaluation["feedback"],
            observation_metadata={
                "activity_id": activity["id"],
                "activity_type": activity["activity_type"],
                "competency": activity["competency"],
                "selected_region": attempt_in.selected_region,
                "selected_coordinate": coord_dict,
                "distance_km": evaluation["distance_km"],
            },
        )
    )

    await db.commit()
    await db.refresh(attempt)

    return MapAttemptOut(
        id=attempt.id,
        user_id=attempt.user_id,
        activity_type=activity["activity_type"],
        activity_key=attempt.activity_key,
        selected_region=attempt_in.selected_region,
        selected_coordinate=coord_dict,
        hints_used=attempt_in.hints_used,
        is_correct=is_correct,
        completed=attempt.completed,
        score=score,
        distance_km=evaluation["distance_km"],
        feedback=evaluation["feedback"],
        created_at=attempt.created_at,
    )


@router.get("/attempts", response_model=list[MapAttemptOut])
async def list_map_attempts(current_user: CurrentUser, db: DatabaseSession):
    activities_by_id = {item["id"]: item for item in load_map_activities()}
    result = await db.execute(
        select(LearningActivityAttempt)
        .where(
            LearningActivityAttempt.user_id == current_user.id,
            LearningActivityAttempt.activity_type == "mapping",
        )
        .order_by(LearningActivityAttempt.created_at.desc(), LearningActivityAttempt.id.desc())
        .limit(50)
    )
    attempts = result.scalars().all()
    out: list[MapAttemptOut] = []
    for row in attempts:
        data = row.response_data or {}
        activity = activities_by_id.get(row.activity_key, {})
        out.append(
            MapAttemptOut(
                id=row.id,
                user_id=row.user_id,
                activity_type=str(
                    data.get("activity_subtype")
                    or activity.get("activity_type")
                    or "find_region"
                ),
                activity_key=row.activity_key,
                selected_region=data.get("selected_region"),
                selected_coordinate=data.get("selected_coordinate"),
                hints_used=int(data.get("hints_used", 0)),
                is_correct=bool(data.get("is_correct", row.completed)),
                completed=row.completed,
                score=float(row.score if row.score is not None else 0.0),
                distance_km=data.get("distance_km"),
                feedback=row.reflection or "",
                created_at=row.created_at,
            )
        )
    return out


@router.get("/progress", response_model=MapCompetencyProgressOut)
async def get_map_progress(current_user: CurrentUser, db: DatabaseSession):
    activities = load_map_activities()
    result = await db.execute(
        select(LearningActivityAttempt).where(
            LearningActivityAttempt.user_id == current_user.id,
            LearningActivityAttempt.activity_type == "mapping",
        )
    )
    attempts = result.scalars().all()
    completed_ids = sorted({row.activity_key for row in attempts if row.completed})
    correct_attempts = sum(
        1 for row in attempts if bool((row.response_data or {}).get("is_correct"))
    )

    competencies: dict[str, dict[str, int]] = {}
    for activity in activities:
        comp = activity["competency"]
        bucket = competencies.setdefault(comp, {"total": 0, "completed": 0})
        bucket["total"] += 1
        if activity["id"] in completed_ids:
            bucket["completed"] += 1

    return MapCompetencyProgressOut(
        total_activities=len(activities),
        completed_activities=len(completed_ids),
        total_attempts=len(attempts),
        correct_attempts=correct_attempts,
        completed_activity_ids=completed_ids,
        competencies=competencies,
    )
