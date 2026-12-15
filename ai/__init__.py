"""CivicEye AI package.

Advisory-only analysis utilities used by the backend:

- classification: suggests a complaint category from text
- duplicate_detection: scores similarity between two reports
- severity: recommends a priority level
- hotspot_analysis: groups complaint locations into hotspots

Every function returns suggestions with a confidence/score; the backend stores
them in ``ai_analysis`` and human users make the final decision (SRS FR-17..22).
"""
