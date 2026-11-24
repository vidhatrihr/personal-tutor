from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.concept import Concept
from app.models.mastery import Mastery
from app.models.user import User
from app.schemas.mastery import MasteryOut

router = APIRouter(prefix="/mastery", tags=["mastery"])


@router.get("", response_model=list[MasteryOut])
async def get_mastery(
    course_id: int | None = None,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    query = select(Mastery, Concept).join(Concept, Mastery.concept_id == Concept.id).where(
        Mastery.user_id == current_user.id
    )
    if course_id is not None:
        query = query.where(Concept.course_id == course_id)

    result = await session.execute(query)
    rows = result.all()

    out = []
    for mastery, concept in rows:
        classification = "unknown"
        if mastery.attempts == 0:
            classification = "unknown"
        elif mastery.score < 0.4:
            classification = "weak"
        elif mastery.score < 0.75:
            classification = "developing"
        else:
            classification = "strong"
        out.append(
            MasteryOut(
                concept_id=mastery.concept_id,
                concept_slug=concept.slug,
                concept_name=concept.name,
                score=mastery.score,
                attempts=mastery.attempts,
                correct=mastery.correct,
                classification=classification,
                next_review_at=mastery.next_review_at,
            )
        )
    return out