"""Duplicate-report scorer (advisory, SRS FR-19).

Stage 1 (always available): text similarity via Jaccard token overlap,
  geographic distance and time difference.

Stage 2 (requires sentence-transformers): semantic cosine similarity using
  the lightweight 'all-MiniLM-L6-v2' model (22 MB). Automatically activated
  when the library is installed.

Combined score is 0–100.  Reports above REVIEW_THRESHOLD are shown to
authorized staff for human confirmation; nothing is auto-rejected.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from functools import lru_cache

from ai.common.geo import haversine_m

MODEL_VERSION = "hybrid-semantic-geo-v1"
NEARBY_RADIUS_M = 500.0
REVIEW_THRESHOLD = 50.0
STRONG_THRESHOLD = 75.0


# ---------------------------------------------------------------------------
# Stage 1 helpers
# ---------------------------------------------------------------------------

def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) > 2}


def text_similarity_jaccard(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return 100.0 * len(ta & tb) / len(ta | tb)


# ---------------------------------------------------------------------------
# Stage 2 — sentence-transformers (optional, loaded lazily)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _load_st_model():
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        print("[ai] sentence-transformers model loaded (all-MiniLM-L6-v2)", flush=True)
        return model
    except ImportError:
        return None
    except Exception as exc:
        print(f"[ai] sentence-transformers unavailable: {exc}", flush=True)
        return None


def _cosine(a, b) -> float:
    import math
    dot = sum(x * y for x, y in zip(a, b))
    mag = math.sqrt(sum(x*x for x in a)) * math.sqrt(sum(x*x for x in b))
    return dot / mag if mag else 0.0


def semantic_similarity(text_a: str, text_b: str) -> float | None:
    """Returns 0-100 cosine similarity via sentence-transformers, or None if unavailable."""
    model = _load_st_model()
    if model is None:
        return None
    try:
        embeddings = model.encode([text_a, text_b], convert_to_numpy=True)
        return float(max(0.0, min(100.0, _cosine(embeddings[0], embeddings[1]) * 100)))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Main scorer
# ---------------------------------------------------------------------------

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
    # --- text similarity ---
    # Try semantic similarity first; fall back to Jaccard if not available
    sem_title = semantic_similarity(new_title, existing_title)
    sem_desc  = semantic_similarity(new_description, existing_description)

    if sem_title is not None and sem_desc is not None:
        text_score = max(sem_title, sem_desc)
        method = "semantic"
    else:
        jac_title = text_similarity_jaccard(new_title, existing_title)
        jac_desc  = text_similarity_jaccard(new_description, existing_description)
        jac_cross = 0.8 * text_similarity_jaccard(new_description, existing_title)
        text_score = max(jac_title, jac_desc, jac_cross)
        method = "jaccard"

    # --- proximity ---
    distance_m = haversine_m(new_lat, new_lon, existing_lat, existing_lon)
    proximity_score = max(0.0, 100.0 * (1.0 - distance_m / (2.0 * NEARBY_RADIUS_M)))

    # --- category ---
    category_score = 100.0 if (new_category and new_category == existing_category) else 0.0

    # --- recency ---
    time_score = 0.0
    if existing_created_at is not None:
        ref = now or datetime.now()
        # normalise timezones
        def _naive(dt: datetime) -> datetime:
            return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt
        age_days = abs((_naive(ref) - _naive(existing_created_at)).total_seconds()) / 86400.0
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
            "text_method": method,
            "distance_m": round(distance_m, 1),
            "proximity_score": round(proximity_score, 2),
            "category_match": bool(category_score),
            "time_score": round(time_score, 2),
        },
        "model_version": MODEL_VERSION,
    }
