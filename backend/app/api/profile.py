from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DatabaseSession
from app.models.learning_observation import LearningObservation
from app.models.student_profile import StudentProfile
from app.schemas.profile import (
    LearningObservationOut,
    LearningObservationsOut,
    LearningObservationSummary,
    ProfileOut,
    ProfileUpdate,
)

router = APIRouter(prefix="/profile", tags=["profile"])


async def _get_or_create_profile(session: DatabaseSession, user_id: int) -> StudentProfile:
    result = await session.execute(
        select(StudentProfile).where(StudentProfile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        profile = StudentProfile(
            user_id=user_id,
            interests=[],
            learning_goals=[],
            accessibility_preferences={},
        )
        session.add(profile)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            result = await session.execute(
                select(StudentProfile).where(StudentProfile.user_id == user_id)
            )
            profile = result.scalar_one_or_none()
            if profile is None:
                raise
            return profile
        await session.refresh(profile)
    return profile


@router.get("", response_model=ProfileOut)
async def get_profile(current_user: CurrentUser, session: DatabaseSession):
    profile = await _get_or_create_profile(session, current_user.id)
    return ProfileOut(
        username=current_user.username,
        preferred_language=current_user.preferred_language,
        grade_level=profile.grade_level,
        age_band=profile.age_band,
        curriculum_board=profile.curriculum_board,
        interests=profile.interests,
        learning_goals=profile.learning_goals,
        accessibility_preferences=profile.accessibility_preferences,
    )


@router.put("", response_model=ProfileOut)
async def update_profile(
    profile_in: ProfileUpdate,
    current_user: CurrentUser,
    session: DatabaseSession,
):
    profile = await _get_or_create_profile(session, current_user.id)

    updates = profile_in.model_dump(exclude_unset=True)
    for field in (
        "grade_level",
        "age_band",
        "curriculum_board",
        "interests",
        "learning_goals",
        "accessibility_preferences",
    ):
        if field in updates:
            setattr(profile, field, updates[field])
    if "preferred_language" in updates:
        current_user.preferred_language = updates["preferred_language"]

    await session.commit()
    await session.refresh(profile)
    return ProfileOut(
        username=current_user.username,
        preferred_language=current_user.preferred_language,
        grade_level=profile.grade_level,
        age_band=profile.age_band,
        curriculum_board=profile.curriculum_board,
        interests=profile.interests,
        learning_goals=profile.learning_goals,
        accessibility_preferences=profile.accessibility_preferences,
    )


@router.get("/learning-observations", response_model=LearningObservationsOut)
async def get_learning_observations(
    current_user: CurrentUser, session: DatabaseSession
):
    result = await session.execute(
        select(LearningObservation)
        .where(LearningObservation.user_id == current_user.id)
        .order_by(LearningObservation.created_at.desc(), LearningObservation.id.desc())
    )
    observations = result.scalars().all()
    helpful_approaches = {
        observation.teaching_approach
        for observation in observations
        if observation.independent_success
        or (
            observation.outcome_score is not None
            and observation.outcome_score >= 0.7
        )
    }

    return LearningObservationsOut(
        observations=[
            LearningObservationOut.model_validate(observation)
            for observation in observations
        ],
        summary=LearningObservationSummary(
            observation_count=len(observations),
            independent_success_count=sum(
                observation.independent_success for observation in observations
            ),
            average_hints_used=(
                sum(observation.hints_used for observation in observations)
                / len(observations)
                if observations
                else 0.0
            ),
            teaching_approaches_that_helped=sorted(helpful_approaches),
        ),
    )
