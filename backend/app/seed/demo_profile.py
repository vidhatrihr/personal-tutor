"""Seed the demo learner's profile and sample learning observations.

Usage:
    python -m app.seed.demo_profile
"""

import asyncio

from sqlalchemy import select

from app.database import async_session_factory
from app.models.learning_observation import LearningObservation
from app.models.concept import Concept
from app.models.course import Course
from app.models.mastery import Mastery
from app.models.student_profile import StudentProfile
from app.models.user import User


async def seed_demo_profile() -> None:
    async with async_session_factory() as session:
        result = await session.execute(select(User).where(User.username == "abc"))
        user = result.scalar_one_or_none()
        if user is None:
            raise SystemExit("Demo user 'abc' was not found. Create that account first.")

        result = await session.execute(
            select(StudentProfile).where(StudentProfile.user_id == user.id)
        )
        profile = result.scalar_one_or_none()
        if profile is None:
            profile = StudentProfile(user_id=user.id)
            session.add(profile)

        profile.grade_level = "Grade 5"
        profile.age_band = "10-11"
        profile.curriculum_board = "CBSE"
        profile.interests = ["space exploration", "drawing", "cricket"]
        profile.learning_goals = [
            "Master multiplication facts",
            "Solve long-division problems independently",
        ]
        profile.accessibility_preferences = {
            "captions": True,
            "reduced_motion": False,
        }

        result = await session.execute(
            select(Course).where(
                Course.owner_id == user.id,
                Course.title == "Grade 5 Mathematics",
            )
        )
        course = result.scalar_one_or_none()
        if course is None:
            course = Course(
                owner_id=user.id,
                title="Grade 5 Mathematics",
                subject="Mathematics",
                grade_level="Grade 5",
                curriculum_board="CBSE",
                description="Practice core Grade 5 mathematics concepts.",
            )
            session.add(course)
            await session.flush()
        course.grade_level = "Grade 5"
        course.subject = "Mathematics"
        course.curriculum_board = "CBSE"

        demo_concepts = [
            {
                "slug": "multiplication-facts",
                "name": "Multiplication facts",
                "score": 0.84,
                "attempts": 5,
                "correct": 4,
                "category": "multiplication",
                "objective": "Recall and apply multiplication facts.",
            },
            {
                "slug": "division-with-remainders",
                "name": "Division with remainders",
                "score": 0.36,
                "attempts": 4,
                "correct": 1,
                "category": "division",
                "objective": "Divide whole numbers and interpret remainders.",
            },
            {
                "slug": "equivalent-fractions",
                "name": "Equivalent fractions",
                "score": 0.62,
                "attempts": 3,
                "correct": 2,
                "category": "fractions",
                "objective": "Identify and generate equivalent fractions.",
            },
        ]
        for concept_order, item in enumerate(demo_concepts):
            result = await session.execute(
                select(Concept).where(
                    Concept.course_id == course.id,
                    Concept.slug == item["slug"],
                )
            )
            concept = result.scalar_one_or_none()
            if concept is None:
                concept = Concept(
                    course_id=course.id,
                    slug=item["slug"],
                    name=item["name"],
                    difficulty=2,
                    order_index=concept_order,
                    skill_category=item["category"],
                    learning_objective=item["objective"],
                )
                session.add(concept)
                await session.flush()

            result = await session.execute(
                select(Mastery).where(
                    Mastery.user_id == user.id,
                    Mastery.concept_id == concept.id,
                )
            )
            mastery = result.scalar_one_or_none()
            if mastery is None:
                mastery = Mastery(
                    user_id=user.id,
                    concept_id=concept.id,
                    score=item["score"],
                    attempts=item["attempts"],
                    correct=item["correct"],
                )
                session.add(mastery)
            else:
                mastery.score = item["score"]
                mastery.attempts = item["attempts"]
                mastery.correct = item["correct"]

        result = await session.execute(
            select(LearningObservation).where(LearningObservation.user_id == user.id)
        )
        if not result.scalars().all():
            session.add_all(
                [
                    LearningObservation(
                        user_id=user.id,
                        teaching_approach="worked_example",
                        evidence_type="answer_accuracy",
                        outcome_score=0.9,
                        hints_used=0,
                        independent_success=True,
                        helpfulness_feedback="The example made the steps clear.",
                    ),
                    LearningObservation(
                        user_id=user.id,
                        teaching_approach="concrete_to_abstract",
                        evidence_type="activity_completion",
                        outcome_score=0.85,
                        hints_used=1,
                        independent_success=False,
                        helpfulness_feedback="Using objects helped explain the idea.",
                    ),
                    LearningObservation(
                        user_id=user.id,
                        teaching_approach="retrieval_practice",
                        evidence_type="independent_completion",
                        outcome_score=0.95,
                        hints_used=0,
                        independent_success=True,
                    ),
                    LearningObservation(
                        user_id=user.id,
                        teaching_approach="socratic_questioning",
                        evidence_type="explanation_quality",
                        outcome_score=0.8,
                        hints_used=1,
                        independent_success=True,
                    ),
                ]
            )

        await session.commit()

    print("Seeded demo profile for user 'abc'.")


if __name__ == "__main__":
    asyncio.run(seed_demo_profile())
