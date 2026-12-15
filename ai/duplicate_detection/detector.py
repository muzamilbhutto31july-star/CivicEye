"""Duplicate-report scorer (advisory, SRS FR-19).

Combines text similarity, geographic distance and time difference into a single
0-100 matching score. Reports above the review threshold are shown to
authorized staff for human confirmation; nothing is auto-rejected.
"""

import re
from datetime import datetime, timezone

from ai.common.geo import haversine_m

MODEL_VERSION = "text-geo-rules-v1"

NEARBY_RADIUS_M = 500.0
REVIEW_THRESHOLD = 50.0
STRONG_THRESHOLD = 75.0


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) > 2}


def text_similarity(a: str, b: str) -> float:
    """Jaccard overlap on token sets, expressed 0-100."""
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return 100.0 * len(ta & tb) / len(ta | tb)


def score_duplicate(
    *,
    new_title: str,
    new_description: str,
    new_category: str | None,
    new_lat: float,
    new_lon: float,
    existing_title: str,
    existing_description: str,
    existing_category: str | None,
    existing_lat: float,
    existing_lon: float,
    existing_created_at: datetime | None = None,
    now: datetime | None = None,
) -> dict:
    text_score = max(
        text_similarity(new_title, existing_title),
        text_similarity(new_description, existing_description),
        0.8 * text_similarity(new_description, existing_title),
    )
    distance_m = haversine_m(new_lat, new_lon, existing_lat, existing_lon)
    proximity_score = max(0.0, 100.0 * (1.0 - distance_m / (2.0 * NEARBY_RADIUS_M)))
    category_score = 100.0 if (new_category and new_category == existing_category) else 0.0

    time_score = 0.0
    if existing_created_at is not None:
        reference = now or datetime.now()
        existing_dt = existing_created_at
        if existing_dt.tzinfo is not None:
            existing_dt = existing_dt.astimezone(timezone.utc).replace(tzinfo=None)
        if reference.tzinfo is not None:
            reference = reference.astimezone(timezone.utc).replace(tzinfo=None)
        age_days = abs((reference - existing_dt).total_seconds()) / 86400.0
        time_score = max(0.0, 100.0 * (1.0 - min(age_days, 30.0) / 30.0))

    combined = (
        0.35 * text_score
        + 0.40 * proximity_score
        + 0.15 * category_score
        + 0.10 * time_score
    )

    if combined >= STRONG_THRESHOLD:
        verdict = "STRONG_MATCH"
    elif combined >= REVIEW_THRESHOLD:
        verdict = "REVIEW_SUGGESTED"
    else:
        verdict = "UNRELATED"

    return {
        "duplicate_score": round(combined, 2),
        "verdict": verdict,
        "components": {
            "text_similarity": round(text_score, 2),
            "distance_m": round(distance_m, 1),
            "proximity_score": round(proximity_score, 2),
            "category_match": bool(category_score),
            "time_score": round(time_score, 2),
        },
        "model_version": MODEL_VERSION,
    }
