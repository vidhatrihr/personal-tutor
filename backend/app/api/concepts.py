from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DatabaseSession
from app.models.concept import Concept
from app.models.concept_prerequisite import ConceptPrerequisite
from app.models.course import Course
from app.schemas.course import ConceptCreate, ConceptOut

router = APIRouter(prefix="/courses/{course_id}/concepts", tags=["concepts"])


@router.get("", response_model=list[ConceptOut])
async def list_concepts(
    course_id: int,
    current_user: CurrentUser,
    session: DatabaseSession,
):
    # Verify course ownership
    course = await session.get(Course, course_id)
    if not course or course.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Course not found"
        )

    result = await session.execute(
        select(Concept)
        .where(Concept.course_id == course_id)
        .order_by(Concept.order_index)
    )
    concepts = result.scalars().all()

    # Load prerequisites per concept
    concept_ids = [c.id for c in concepts]
    prereq_map: dict[int, list[str]] = {c.id: [] for c in concepts}
    if concept_ids:
        result = await session.execute(
            select(ConceptPrerequisite, Concept.slug)
            .join(Concept, ConceptPrerequisite.prerequisite_id == Concept.id)
            .where(ConceptPrerequisite.concept_id.in_(concept_ids))
        )
        for cp, prereq_slug in result.all():
            prereq_map[cp.concept_id].append(prereq_slug)

    out = []
    for c in concepts:
        out.append(
            ConceptOut(
                id=c.id,
                course_id=c.course_id,
                slug=c.slug,
                name=c.name,
                description=c.description,
                skill_category=c.skill_category,
                learning_objective=c.learning_objective,
                difficulty=c.difficulty,
                order_index=c.order_index,
                prerequisites=prereq_map.get(c.id, []),
            )
        )
    return out


@router.post("", response_model=ConceptOut, status_code=status.HTTP_201_CREATED)
async def create_concept(
    course_id: int,
    concept_in: ConceptCreate,
    current_user: CurrentUser,
    session: DatabaseSession,
):
    course = await session.get(Course, course_id)
    if not course or course.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Course not found"
        )

    # Verify slug uniqueness within course
    result = await session.execute(
        select(Concept).where(
            Concept.course_id == course_id, Concept.slug == concept_in.slug
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Slug already exists"
        )

    concept = Concept(
        course_id=course_id,
        slug=concept_in.slug,
        name=concept_in.name,
        description=concept_in.description,
        skill_category=concept_in.skill_category,
        learning_objective=concept_in.learning_objective,
        difficulty=concept_in.difficulty,
        order_index=concept_in.order_index,
    )
    session.add(concept)
    await session.commit()
    await session.refresh(concept)
    return ConceptOut(
        id=concept.id,
        course_id=concept.course_id,
        slug=concept.slug,
        name=concept.name,
        description=concept.description,
        skill_category=concept.skill_category,
        learning_objective=concept.learning_objective,
        difficulty=concept.difficulty,
        order_index=concept.order_index,
        prerequisites=[],
    )
