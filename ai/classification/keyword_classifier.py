"""Keyword-based complaint classifier (stage 1 of the AI roadmap).

Trained sentence-transformer models replace this module later; the interface
(``suggest_category(text) -> dict``) stays stable so callers do not change.
"""

MODEL_VERSION = "keyword-v1"

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Road Damage": [
        "road", "pothole", "street broken", "asphalt", "cracked road", "speed breaker",
        "pavement damaged", "footpath broken",
    ],
    "Garbage Accumulation": [
        "garbage", "rubbish", "trash", "waste", "dump", "overflowing bin", "filth",
        "cleanliness", "bad smell",
    ],
    "Water Supply": [
        "water", "leakage", "pipeline leak", "no water", "water supply", "burst pipe",
        "contaminated water",
    ],
    "Drainage and Sewage": [
        "drainage", "drain", "sewage", "sewer", "blocked drain", "overflow drain",
        "stagnant water",
    ],
    "Streetlight Failure": [
        "streetlight", "street light", "lamp", "light not working", "dark street", "bulb",
    ],
    "Open Manholes": [
        "manhole", "open pit", "uncovered", "dangerous hole",
    ],
    "Public Property Damage": [
        "park bench", "public property", "school wall", "hospital gate", "bus stop",
        "broken pole", "damaged building",
    ],
}

_STRONG_CUES = ["danger", "urgent", "accident", "injured", "children", "school", "hospital", "hospital entrance"]


def suggest_category(text: str) -> dict:
    """Return a category suggestion with an advisory confidence score."""
    haystack = (text or "").lower()
    scores: dict[str, int] = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        scores[category] = sum(1 for kw in keywords if kw in haystack)

    best_category, best_hits = max(scores.items(), key=lambda kv: kv[1], default=("Other", 0))
    total_hits = sum(scores.values())

    if best_hits == 0:
        return {
            "predicted_category": "Other",
            "confidence": 20.0,
            "explanation": "No category keywords were recognised in the description.",
            "model_version": MODEL_VERSION,
        }

    confidence = min(95.0, 40.0 + 25.0 * best_hits + (10.0 if best_hits == total_hits else 0.0))
    explanation = (
        f"Matched {best_hits} keyword(s) for '{best_category}' "
        f"out of {total_hits} total keyword matches."
    )
    return {
        "predicted_category": best_category,
        "confidence": round(confidence, 2),
        "explanation": explanation,
        "model_version": MODEL_VERSION,
    }
