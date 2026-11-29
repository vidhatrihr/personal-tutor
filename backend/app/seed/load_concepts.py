"""Idempotent seed loader for concept maps.

Validates that the prerequisite graph is a DAG and that all referenced
slugs exist before loading. Re-running does not duplicate data.

Usage:
    python -m app.seed.load_concepts app/seed/ai_search.json
"""

from __future__ import annotations

import json
import sys
from collections import deque
from pathlib import Path
from typing import Any

from sqlalchemy import select

from app.database import async_session_factory
from app.models.concept import Concept
from app.models.concept_prerequisite import ConceptPrerequisite
from app.models.course import Course
from app.models.user import User


def _validate_dag(concepts: list[dict[str, Any]]) -> None:
    """Raise ValueError if the prerequisite graph has a cycle."""
    by_slug: dict[str, dict[str, Any]] = {c["slug"]: c for c in concepts}

    # Every referenced prerequisite slug must exist.
    for c in concepts:
        for prereq in c.get("prerequisites", []):
            if prereq not in by_slug:
                raise ValueError(
                    f"Concept '{c['slug']}' references unknown prerequisite '{prereq}'"
                )

    # Detect cycles via Kahn's algorithm.
    in_degree = {c["slug"]: 0 for c in concepts}
    dependents: dict[str, list[str]] = {c["slug"]: [] for c in concepts}
    for c in concepts:
        for prereq in c.get("prerequisites", []):
            in_degree[c["slug"]] += 1
            dependents[prereq].append(c["slug"])

    queue = deque([s for s, deg in in_degree.items() if deg == 0])
    visited = 0
    while queue:
        node = queue.popleft()
        visited += 1
        for dependent in dependents[node]:
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                queue.append(dependent)

    if visited != len(concepts):
        remaining = [s for s, deg in in_degree.items() if deg > 0]
        raise ValueError(f"Cycle detected in concept map involving: {remaining}")


async def load_concepts(json_path: str) -> None:
    """Load a concept map JSON file into the database idempotently."""
    data = Path(json_path).read_text(encoding="utf-8")
    payload = json.loads(data)

    course_data = payload["course"]
    concepts_data = payload["concepts"]

    _validate_dag(concepts_data)

    async with async_session_factory() as session:
        # Ensure the dev user exists (created by the auth seam in real usage).
        result = await session.execute(select(User).where(User.email == "dev@local"))
        dev_user = result.scalar_one_or_none()
        if dev_user is None:
            dev_user = User(
                email="dev@local",
                username="dev",
                hashed_password=None,
                preferred_language="en",
                level="beginner",
            )
            session.add(dev_user)
            await session.commit()
            await session.refresh(dev_user)

        # Idempotent: create course if missing.
        result = await session.execute(
            select(Course).where(Course.title == course_data["title"])
        )
        course = result.scalar_one_or_none()
        if course is None:
            course = Course(
                title=course_data["title"],
                description=course_data.get("description"),
                owner_id=dev_user.id,
            )
            session.add(course)
            await session.commit()
            await session.refresh(course)

        # Load concepts idempotently by (course_id, slug).
        by_slug: dict[str, Concept] = {}
        for c in concepts_data:
            result = await session.execute(
                select(Concept).where(
                    Concept.course_id == course.id, Concept.slug == c["slug"]
                )
            )
            concept = result.scalar_one_or_none()
            if concept is None:
                concept = Concept(
                    course_id=course.id,
                    slug=c["slug"],
                    name=c["name"],
                    description=c.get("description"),
                    difficulty=c.get("difficulty", 1),
                    order_index=c.get("order_index", 0),
                )
                session.add(concept)
                await session.commit()
                await session.refresh(concept)
            by_slug[c["slug"]] = concept

        # Load prerequisites idempotently.
        for c in concepts_data:
            concept = by_slug[c["slug"]]
            for prereq_slug in c.get("prerequisites", []):
                prereq = by_slug[prereq_slug]
                result = await session.execute(
                    select(ConceptPrerequisite).where(
                        ConceptPrerequisite.concept_id == concept.id,
                        ConceptPrerequisite.prerequisite_id == prereq.id,
                    )
                )
                if result.scalar_one_or_none() is None:
                    session.add(
                        ConceptPrerequisite(
                            concept_id=concept.id,
                            prerequisite_id=prereq.id,
                        )
                    )
        await session.commit()

    print(f"Loaded course '{course.title}' with {len(concepts_data)} concepts.")


if __name__ == "__main__":
    import asyncio

    if len(sys.argv) < 2:
        print("Usage: python -m app.seed.load_concepts <path-to-concept-map.json>")
        sys.exit(1)

    asyncio.run(load_concepts(sys.argv[1]))
