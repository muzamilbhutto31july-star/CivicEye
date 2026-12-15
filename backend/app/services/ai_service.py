"""Bridge between the backend and the repository-root ``ai`` package."""

from app.core.paths import REPO_ROOT  # noqa: F401  (registers sys.path entry)

from ai.classification import suggest_category
from ai.duplicate_detection import score_duplicate
from ai.hotspot_analysis import find_hotspots
from ai.severity import estimate_severity

__all__ = ["suggest_category", "score_duplicate", "estimate_severity", "find_hotspots"]
