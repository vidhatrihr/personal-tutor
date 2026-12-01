from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DatabaseSession
from app.models.course import Course
from app.models.concept import Concept
from app.models.concept_prerequisite import ConceptPrerequisite
from app.schemas.course import CourseCreate, CourseOut

router = APIRouter(prefix="/courses", tags=["courses"])


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
async def create_course(
    course_in: CourseCreate,
    current_user: CurrentUser,
    session: DatabaseSession,
):
    course = Course(
        title=course_in.title,
        description=course_in.description,
        grade_level=course_in.grade_level,
        subject=course_in.subject,
        curriculum_board=course_in.curriculum_board,
        owner_id=current_user.id,
    )
    session.add(course)
    await session.commit()
    await session.refresh(course)
    return course


@router.get("", response_model=list[CourseOut])
async def list_courses(
    current_user: CurrentUser,
    session: DatabaseSession,
):
    result = await session.execute(
        select(Course).where(
            Course.owner_id == current_user.id,
            Course.title == "Grade 5 Mathematics",
        )
    )
    default_course = result.scalar_one_or_none()
    if default_course is None:
        default_course = Course(
            title="Grade 5 Mathematics",
            description="Adaptive mathematics tutoring for Grade 5.",
            grade_level="5",
            subject="Mathematics",
            owner_id=current_user.id,
        )
        session.add(default_course)
        await session.flush()
        definitions = [
            ("multiplication-equal-groups", "Multiplication as equal groups", "Understand multiplication as repeated equal groups."),
            ("division-equal-grouping", "Division as equal grouping", "Share objects into equal groups."),
            ("division-remainders", "Division with remainders", "Interpret division when objects remain."),
            ("multiplication-word-problems", "Multiplication word problems", "Choose multiplication and explain a solution."),
            ("division-word-problems", "Division word problems", "Choose division and explain a solution."),
        ]
        concepts = {}
        for index, (slug, name, objective) in enumerate(definitions, start=1):
            concept = Concept(
                course_id=default_course.id,
                slug=slug,
                name=name,
                description=objective,
                skill_category="mathematics",
                learning_objective=objective,
                difficulty=1 if index < 3 else 2,
                order_index=index,
            )
            session.add(concept)
            concepts[slug] = concept
        await session.flush()
        session.add_all([
            ConceptPrerequisite(concept_id=concepts["division-equal-grouping"].id, prerequisite_id=concepts["multiplication-equal-groups"].id),
            ConceptPrerequisite(concept_id=concepts["division-remainders"].id, prerequisite_id=concepts["division-equal-grouping"].id),
            ConceptPrerequisite(concept_id=concepts["multiplication-word-problems"].id, prerequisite_id=concepts["multiplication-equal-groups"].id),
            ConceptPrerequisite(concept_id=concepts["division-word-problems"].id, prerequisite_id=concepts["division-equal-grouping"].id),
        ])
        await session.commit()
    result = await session.execute(
        select(Course).where(Course.owner_id == current_user.id)
    )
    return result.scalars().all()


@router.get("/{course_id}", response_model=CourseOut)
async def get_course(
    course_id: int,
    current_user: CurrentUser,
    session: DatabaseSession,
):
    course = await session.get(Course, course_id)
    if not course or course.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Course not found"
        )
    return course
