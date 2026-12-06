"""Deterministic mapping evaluation helpers (no LLM calls)."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

SEED_PATH = Path(__file__).resolve().parent.parent / "seed" / "map_activities.json"
METADATA_ATTRIBUTION = {
    "source": "DataMeet India community via geoBoundaries (gbOpen IND ADM1)",
    "release_year": "2011",
    "build_date": "Nov 06, 2026",
    "license": "Creative Commons Attribution 2.5 India (CC BY 2.5 IN)",
    "license_url": "https://creativecommons.org/licenses/by/2.5/in/",
    "api_url": "https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/",
    "asset_path": "/maps/india-adm1.geojson",
    "teacher_verification_note": (
        "Check source metadata and verify boundary representation with a teacher "
        "before presenting this dataset as an examination-accurate India political map."
    ),
}


def load_map_activities() -> list[dict[str, Any]]:
    with SEED_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def get_map_activity(activity_id: str) -> dict[str, Any] | None:
    return next((item for item in load_map_activities() if item["id"] == activity_id), None)


def normalize_region_name(name: str) -> str:
    cleaned = name.strip().casefold().replace("&", " and ")
    return re.sub(r"\s+", " ", cleaned)


def haversine_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_km * c


def compute_attempt_score(is_correct: bool, hints_used: int) -> float:
    if not is_correct:
        return 0.0
    penalty = max(0, hints_used) * 0.15
    return round(max(0.4, 1.0 - penalty), 2)


def evaluate_map_selection(
    activity: dict[str, Any],
    *,
    selected_region: str | None = None,
    selected_lat: float | None = None,
    selected_lng: float | None = None,
) -> dict[str, Any]:
    activity_type = activity["activity_type"]
    target = activity["target_location"]
    feedback_copy = activity.get("feedback", {})

    if activity_type == "find_region":
        if not selected_region or not selected_region.strip():
            raise ValueError("selected_region is required for find_region activities")
        expected_names = [target["name"], *target.get("aliases", [])]
        normalized_expected = {normalize_region_name(name) for name in expected_names}
        is_correct = normalize_region_name(selected_region) in normalized_expected
        return {
            "is_correct": is_correct,
            "expected_name": target["name"],
            "distance_km": None,
            "feedback": (
                feedback_copy.get("correct", f"Correct! You selected {target['name']}.")
                if is_correct
                else feedback_copy.get(
                    "incorrect",
                    f"You selected {selected_region}. Keep looking and try again!",
                )
            ),
        }

    if activity_type == "find_location":
        if selected_lat is None or selected_lng is None:
            raise ValueError(
                "selected_coordinate (lat, lng) is required for find_location activities"
            )
        distance_km = round(
            haversine_distance_km(
                selected_lat,
                selected_lng,
                float(target["lat"]),
                float(target["lng"]),
            ),
            2,
        )
        tolerance_km = float(target.get("tolerance_km", 100.0))
        is_correct = distance_km <= tolerance_km
        return {
            "is_correct": is_correct,
            "expected_name": target["name"],
            "distance_km": distance_km,
            "feedback": (
                feedback_copy.get(
                    "correct",
                    f"Well done! Your marker is {distance_km} km from {target['name']}.",
                )
                if is_correct
                else feedback_copy.get(
                    "incorrect",
                    f"Your marker is about {distance_km} km away. Try again!",
                )
            ),
        }

    raise ValueError(f"Unsupported activity_type: {activity_type}")
