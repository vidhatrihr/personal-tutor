from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DatabaseSession
from app.models.course import Course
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
