"""Complaint classifier (SRS FR-17/18).

Stage 1 (always available): keyword matching with confidence scoring.
Stage 2 (requires sentence-transformers): zero-shot semantic classification.
  Uses cosine similarity between the complaint text and each category label.

The interface (suggest_category) is stable — callers do not change when
the model upgrades.
"""

from __future__ import annotations
from functools import lru_cache

MODEL_VERSION = "hybrid-keyword-semantic-v1"

CATEGORIES: dict[str, list[str]] = {
    "Road Damage": ["road", "pothole", "street broken", "asphalt", "cracked road",
                    "speed breaker", "pavement damaged", "footpath broken"],
    "Garbage Accumulation": ["garbage", "rubbish", "trash", "waste", "dump",
                              "overflowing bin", "filth", "cleanliness", "bad smell"],
    "Water Supply": ["water", "leakage", "pipeline", "no water", "water supply",
                     "burst pipe", "contaminated water"],
    "Drainage and Sewage": ["drainage", "drain", "sewage", "sewer", "blocked drain",
                             "overflow drain", "stagnant water"],
    "Streetlight Failure": ["streetlight", "street light", "lamp", "light not working",
                             "dark street", "bulb"],
    "Open Manholes": ["manhole", "open pit", "uncovered", "dangerous hole"],
    "Public Property Damage": ["park bench", "public property", "school wall",
                                "hospital gate", "bus stop", "broken pole"],
}

CATEGORY_DESCRIPTIONS = {
    "Road Damage": "damaged road pothole broken asphalt pavement street infrastructure",
    "Garbage Accumulation": "garbage trash rubbish waste dump filth cleanliness sanitation",
    "Water Supply": "water supply leakage pipeline burst contaminated drinking water",
    "Drainage and Sewage": "drainage sewage drain blocked overflow stagnant sewer",
    "Streetlight Failure": "streetlight lamp light dark street bulb electric",
    "Open Manholes": "manhole open uncovered dangerous pit hole",
    "Public Property Damage": "public property damage park bench school hospital bus stop pole",
}


@lru_cache(maxsize=1)
def _load_st_model():
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        return model
    except Exception:
        return None


def _cosine(a, b) -> float:
    import math
    dot = sum(x * y for x, y in zip(a, b))
    mag = math.sqrt(sum(x*x for x in a)) * math.sqrt(sum(x*x for x in b))
    return dot / mag if mag else 0.0


def _semantic_classify(text: str) -> dict | None:
    model = _load_st_model()
    if model is None:
        return None
    try:
        all_texts = [text] + list(CATEGORY_DESCRIPTIONS.values())
        embeddings = model.encode(all_texts, convert_to_numpy=True)
        query_emb = embeddings[0]
        category_names = list(CATEGORY_DESCRIPTIONS.keys())
        scores = {
            cat: float(_cosine(query_emb, embeddings[i + 1]))
            for i, cat in enumerate(category_names)
        }
        best = max(scores, key=scores.__getitem__)
        best_score = scores[best]
        confidence = min(95.0, 40.0 + best_score * 60.0)
        return {
            "predicted_category": best,
            "confidence": round(confidence, 2),
            "explanation": f"Semantic similarity to '{best}' category: {best_score:.2f}.",
            "model_version": MODEL_VERSION,
            "method": "semantic",
        }
    except Exception:
        return None


def _keyword_classify(text: str) -> dict:
    haystack = (text or "").lower()
    scores: dict[str, int] = {}
    for category, keywords in CATEGORIES.items():
        scores[category] = sum(1 for kw in keywords if kw in haystack)
    best, best_hits = max(scores.items(), key=lambda kv: kv[1])
    total_hits = sum(scores.values())
    if best_hits == 0:
        return {
            "predicted_category": "Other",
            "confidence": 20.0,
            "explanation": "No category keywords recognised in the description.",
            "model_version": MODEL_VERSION,
            "method": "keyword",
        }
    confidence = min(95.0, 40.0 + 25.0 * best_hits + (10.0 if best_hits == total_hits else 0.0))
    return {
        "predicted_category": best,
        "confidence": round(confidence, 2),
        "explanation": f"Matched {best_hits} keyword(s) for '{best}' "
                       f"out of {total_hits} total keyword matches.",
        "model_version": MODEL_VERSION,
        "method": "keyword",
    }


def suggest_category(text: str) -> dict:
    """Return a category suggestion with confidence.  Tries semantic first."""
    result = _semantic_classify(text)
    return result if result is not None else _keyword_classify(text)
