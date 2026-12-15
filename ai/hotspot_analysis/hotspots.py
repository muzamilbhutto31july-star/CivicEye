"""Geographic hotspot detection (SRS FR-42/FR-53).

On PostgreSQL + PostGIS the authoritative implementation is the
``nearby_complaints`` SQL function in database/schema/schema.sql. This module
gives a database-independent grid-clustering fallback used by the API layer
and by offline evaluation notebooks.
"""

from ai.common.geo import haversine_m

GRID_DEGREES = 0.0025  # ~275m cells at Shikarpur's latitude


def find_hotspots(points: list[dict], min_reports: int = 3) -> list[dict]:
    """Group points ({lat, lon, category_id, complaint_id}) into grid cells."""
    cells: dict[tuple[int, int], list[dict]] = {}
    for p in points:
        key = (round(p["lat"] / GRID_DEGREES), round(p["lon"] / GRID_DEGREES))
        cells.setdefault(key, []).append(p)

    hotspots = []
    for (gx, gy), members in cells.items():
        if len(members) < min_reports:
            continue
        lat = sum(m["lat"] for m in members) / len(members)
        lon = sum(m["lon"] for m in members) / len(members)
        spread_m = max(
            (haversine_m(lat, lon, m["lat"], m["lon"]) for m in members), default=0.0
        )
        hotspots.append(
            {
                "center_lat": round(lat, 6),
                "center_lon": round(lon, 6),
                "report_count": len(members),
                "radius_m": round(spread_m, 1),
                "complaint_ids": [str(m["complaint_id"]) for m in members],
                "top_category_id": max(
                    {m.get("category_id") for m in members},
                    key=lambda c: sum(1 for m in members if m.get("category_id") == c),
                ),
            }
        )
    hotspots.sort(key=lambda h: h["report_count"], reverse=True)
    return hotspots
