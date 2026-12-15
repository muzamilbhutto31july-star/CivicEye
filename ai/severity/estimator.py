"""Rule-based severity estimation (advisory, SRS FR-20)."""

MODEL_VERSION = "severity-rules-v1"

BASE_SEVERITY = {
    "Open Manholes": 65,
    "Road Damage": 55,
    "Drainage and Sewage": 55,
    "Water Supply": 50,
    "Garbage Accumulation": 40,
    "Streetlight Failure": 35,
    "Public Property Damage": 30,
    "Other": 30,
}

URGENT_WORDS = ["danger", "urgent", "accident", "injured", "child", "children", "school", "hospital", "flood", "sewage entering", "no water for days"]
SCALE_WORDS = ["whole street", "entire area", "many houses", "large", "huge", "several days", "weeks"]

LEVELS = [(75, "CRITICAL"), (55, "HIGH"), (35, "MEDIUM"), (0, "LOW")]


def estimate_severity(
    *,
    category: str | None,
    description: str,
    supporting_reports: int = 1,
) -> dict:
    haystack = (description or "").lower()
    score = float(BASE_SEVERITY.get(category or "Other", 30))

    if any(w in haystack for w in URGENT_WORDS):
        score += 15
    if any(w in haystack for w in SCALE_WORDS):
        score += 8
    # independent citizen reports about the same problem raise urgency
    score += min(15.0, (max(supporting_reports, 1) - 1) * 5.0)

    score = max(0.0, min(100.0, score))
    level = next((label for threshold, label in LEVELS if score >= threshold), "LOW")

    reasons = [f"base score for category '{category or 'Other'}'"]
    if any(w in haystack for w in URGENT_WORDS):
        reasons.append("urgent language detected in the description")
    if supporting_reports > 1:
        reasons.append(f"{supporting_reports} citizen reports reference this problem")

    return {
        "severity_level": level,
        "severity_score": round(score, 2),
        "explanation": "; ".join(reasons) + ".",
        "model_version": MODEL_VERSION,
    }
