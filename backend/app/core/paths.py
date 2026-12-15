"""Path helpers so the backend can import the repository-root `ai` package."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]  # .../backend
REPO_ROOT = BACKEND_DIR.parent                     # .../CivicEye

STORAGE_DIR = REPO_ROOT / "storage"
IMAGE_STORAGE_DIR = STORAGE_DIR / "complaint_images"
RESOLUTION_IMAGE_DIR = STORAGE_DIR / "resolution_images"

for p in (str(REPO_ROOT),):
    if p not in sys.path:
        sys.path.insert(0, p)
