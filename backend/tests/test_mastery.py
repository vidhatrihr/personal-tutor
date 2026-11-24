"""Unit tests for the mastery service (pure functions, no DB)."""

import pytest
from datetime import datetime, timedelta, timezone

from app.services.mastery import (
    classify,
    next_review_at,
    update_mastery,
    weakest_concepts,
)

BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


class TestUpdateMastery:
    async def test_first_attempt_correct(self):
        new_score = update_mastery(score=0.0, attempts=0, outcome=1.0, difficulty=1)
        assert new_score == pytest.approx(0.0 + 0.4 * (1.0 - 0.0) * 0.8)

    async def test_first_attempt_wrong(self):
        new_score = update_mastery(score=0.5, attempts=0, outcome=0.0, difficulty=1)
        assert new_score == pytest.approx(0.5 + 0.4 * (0.0 - 0.5) * 0.8)

    async def test_clamping_upper(self):
        new_score = update_mastery(score=0.9, attempts=0, outcome=1.0, difficulty=5)
        assert new_score <= 1.0

    async def test_clamping_lower(self):
        new_score = update_mastery(score=0.05, attempts=0, outcome=0.0, difficulty=1)
        assert new_score >= 0.0

    async def test_partial_credit(self):
        new_score = update_mastery(score=0.5, attempts=0, outcome=0.5, difficulty=1)
        assert new_score == pytest.approx(0.5)

    async def test_difficulty_scaling(self):
        easy = update_mastery(score=0.5, attempts=0, outcome=1.0, difficulty=1)
        hard = update_mastery(score=0.5, attempts=0, outcome=1.0, difficulty=5)
        assert hard > easy

    async def test_alpha_changes_after_3_attempts(self):
        s1 = update_mastery(score=0.0, attempts=2, outcome=1.0, difficulty=1)
        s2 = update_mastery(score=0.0, attempts=3, outcome=1.0, difficulty=1)
        assert s1 == pytest.approx(0.32)
        assert s2 == pytest.approx(0.16)


class TestNextReviewAt:
    async def test_weak_score_review_in_1_day(self):
        result = next_review_at(0.2, BASE)
        assert result == BASE + timedelta(days=1)

    async def test_developing_score_review_in_3_days(self):
        result = next_review_at(0.5, BASE)
        assert result == BASE + timedelta(days=3)

    async def test_strongish_score_review_in_7_days(self):
        result = next_review_at(0.8, BASE)
        assert result == BASE + timedelta(days=7)

    async def test_mastered_score_review_in_14_days(self):
        result = next_review_at(0.9, BASE)
        assert result == BASE + timedelta(days=14)

    async def test_boundary_0_4(self):
        result = next_review_at(0.4, BASE)
        assert result == BASE + timedelta(days=3)

    async def test_boundary_0_85(self):
        result = next_review_at(0.85, BASE)
        assert result == BASE + timedelta(days=14)


class TestClassify:
    async def test_unknown_zero_attempts(self):
        assert classify(0.0, 0) == "unknown"
        assert classify(0.9, 0) == "unknown"

    async def test_weak(self):
        assert classify(0.0, 1) == "weak"
        assert classify(0.39, 1) == "weak"

    async def test_developing(self):
        assert classify(0.4, 1) == "developing"
        assert classify(0.74, 1) == "developing"

    async def test_strong(self):
        assert classify(0.75, 1) == "strong"
        assert classify(1.0, 1) == "strong"


class TestWeakestConcepts:
    async def test_sorts_weakest_first(self):
        rows = [
            {"concept_slug": "a", "classification": "strong", "score": 0.9},
            {"concept_slug": "b", "classification": "weak", "score": 0.2},
            {"concept_slug": "c", "classification": "unknown", "score": 0.0},
        ]
        result = weakest_concepts(rows, {})
        order = [r["concept_slug"] for r in result]
        assert order == ["c", "b", "a"]

    async def test_flags_root_cause(self):
        rows = [
            {"concept_slug": "bfs", "classification": "weak", "score": 0.2},
            {"concept_slug": "dfs", "classification": "weak", "score": 0.3},
        ]
        result = weakest_concepts(rows, {"dfs": ["bfs"], "bfs": []})
        by_slug = {r["concept_slug"]: r for r in result}
        assert by_slug["dfs"]["root_cause"] is True
        assert by_slug["bfs"]["root_cause"] is False

    async def test_no_root_cause_when_prereq_strong(self):
        rows = [
            {"concept_slug": "bfs", "classification": "strong", "score": 0.9},
            {"concept_slug": "dfs", "classification": "weak", "score": 0.3},
        ]
        result = weakest_concepts(rows, {"dfs": ["bfs"], "bfs": []})
        by_slug = {r["concept_slug"]: r for r in result}
        assert by_slug["dfs"]["root_cause"] is False
