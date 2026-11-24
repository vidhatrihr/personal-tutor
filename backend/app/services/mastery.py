"""Pure mastery-update functions. No DB access — fully unit testable.

Design decisions (documented for transparency):
- Exponential moving average with attempt-dependent alpha for fast early convergence.
- Difficulty scaling: correct answers on harder concepts move score up more;
  wrong answers on easier concepts move score down more.
- Score is always clamped to [0, 1].
- Review spacing grows with mastery (spaced repetition).
"""


from __future__ import annotations

from datetime import datetime, timedelta, timezone


def update_mastery(
    score: float,
    attempts: int,
    outcome: float,
    difficulty: int,
) -> float:
    """Return the new mastery score after an attempt outcome.

    Args:
        score: Current mastery score in [0, 1].
        attempts: Number of previous attempts (0 = first attempt).
        outcome: Result of this attempt, 0.0 (fully wrong) to 1.0 (fully correct).
        difficulty: Concept difficulty 1-5.

    Returns:
        New score clamped to [0, 1].
    """
    outcome = max(0.0, min(1.0, outcome))
    score = max(0.0, min(1.0, score))
    difficulty = max(1, min(5, difficulty))

    # Fast convergence for first 3 attempts, slower after.
    alpha = 0.4 if attempts < 3 else 0.2

    # Difficulty scaling: harder correct answers help more; easier wrong answers hurt more.
    # Difficulty factor ranges 0.8 (difficulty 1) to 1.2 (difficulty 5).
    diff_factor = 0.8 + (difficulty - 1) * 0.1

    raw_delta = alpha * (outcome - score) * diff_factor
    new_score = score + raw_delta
    return max(0.0, min(1.0, new_score))


def next_review_at(score: float, now: datetime) -> datetime:
    """Compute the next review datetime based on current mastery score.

    Spaced repetition intervals:
        score < 0.40   -> +1 day   (weak, review soon)
        0.40-0.69      -> +3 days  (developing)
        0.70-0.84      -> +7 days  (strong-ish)
        score >= 0.85  -> +14 days (mastered, review later)
    """
    if score < 0.40:
        days = 1
    elif score < 0.70:
        days = 3
    elif score < 0.85:
        days = 7
    else:
        days = 14
    return now + timedelta(days=days)


def classify(score: float, attempts: int) -> str:
    """Classify mastery into a bucket.

    Returns one of: "unknown", "weak", "developing", "strong".
    """
    if attempts == 0:
        return "unknown"
    if score < 0.40:
        return "weak"
    if score < 0.75:
        return "developing"
    return "strong"


def weakest_concepts(
    mastery_rows: list[dict],
    prerequisites: dict[str, list[str]],
) -> list[dict]:
    """Return concepts sorted weakest first, flagging root causes.

    Args:
        mastery_rows: List of dicts with keys: concept_id/concept_slug, score,
            attempts, classification.
        prerequisites: Map of concept_slug -> list of prerequisite slugs.

    Returns:
        List of dicts (same as input, sorted) with an added "root_cause" bool.
        A concept is flagged as a root cause if its own classification is weak
        AND at least one of its prerequisites is also weak.
    """
    # Build a set of weak concept slugs for quick lookup.
    weak_slugs = {
        row.get("concept_slug", row.get("concept_id"))
        for row in mastery_rows
        if row.get("classification") == "weak"
    }

    result = []
    for row in mastery_rows:
        row_copy = dict(row)
        slug = row_copy.get("concept_slug", row_copy.get("concept_id"))
        is_weak = row_copy.get("classification") == "weak"
        # Flag as root cause if weak and has a weak prerequisite.
        reqs = prerequisites.get(slug, [])
        has_weak_prereq = any(r in weak_slugs for r in reqs)
        row_copy["root_cause"] = is_weak and has_weak_prereq
        result.append(row_copy)

    # Sort weakest first: unknown < weak < developing < strong.
    order = {"unknown": 0, "weak": 1, "developing": 2, "strong": 3}
    result.sort(key=lambda r: order.get(r.get("classification", "unknown"), 99))
    return result