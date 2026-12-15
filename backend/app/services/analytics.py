from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Category, Complaint, Feedback, Location, StatusHistory
from app.services import ai_service


def _counts_by_status(db: Session, *conditions) -> dict[str, int]:
    rows = db.execute(
        select(Complaint.status, func.count())
        .where(*conditions)
        .group_by(Complaint.status)
    ).all()
    return {status: count for status, count in rows}


def summary(db: Session, *, user, scope: str) -> dict:
    conditions = []
    if scope == "citizen":
        conditions.append(Complaint.user_id == user.user_id)
    elif scope == "organization":
        from app.services.complaints import _org_ids_of
        org_ids = list(_org_ids_of(user))
        conditions.append(Complaint.organization_id.in_(org_ids) if org_ids else Complaint.complaint_id.is_(None))

    counts = _counts_by_status(db, *conditions)
    total = sum(counts.values())

    rating_query = (
        select(func.avg(Feedback.rating))
        .join(Complaint, Complaint.complaint_id == Feedback.complaint_id)
    )
    if conditions:
        rating_query = rating_query.where(*conditions)
    avg_rating = db.scalar(rating_query)

    top_categories = db.execute(
        select(Category.category_name, func.count())
        .join(Complaint, Complaint.category_id == Category.category_id)
        .where(*conditions)
        .group_by(Category.category_name)
        .order_by(func.count().desc())
        .limit(5)
    ).all()

    return {
        "scope": scope,
        "total": total,
        "by_status": counts,
        "pending": counts.get("SUBMITTED", 0) + counts.get("UNDER_REVIEW", 0) + counts.get("VERIFIED", 0),
        "resolved": counts.get("RESOLVED", 0) + counts.get("CLOSED", 0),
        "rejected": counts.get("REJECTED", 0),
        "reopened": counts.get("REOPENED", 0),
        "average_rating": round(float(avg_rating), 2) if avg_rating is not None else None,
        "top_categories": [{"category": name, "count": count} for name, count in top_categories],
    }


def hotspots(db: Session, *, min_reports: int = 3) -> list[dict]:
    rows = db.execute(
        select(Complaint.complaint_id, Complaint.category_id, Location.latitude, Location.longitude)
        .join(Location, Location.complaint_id == Complaint.complaint_id)
        .where(Complaint.status.notin_(("REJECTED", "WITHDRAWN")))
    ).all()
    points = [
        {"complaint_id": str(cid), "category_id": cat, "lat": lat, "lon": lon}
        for cid, cat, lat, lon in rows
    ]
    return ai_service.find_hotspots(points, min_reports=min_reports)


def export_csv(db: Session, *, user, scope: str) -> str:
    """Role-aware CSV export for organization/citizen reporting (SRS FR-54)."""
    conditions = []
    if scope == "citizen":
        conditions.append(Complaint.user_id == user.user_id)
    else:
        from app.services.complaints import _org_ids_of
        org_ids = list(_org_ids_of(user))
        if "SUPER_ADMIN" not in {ur.role.role_name for ur in user.roles}:
            conditions.append(Complaint.organization_id.in_(org_ids) if org_ids
                              else Complaint.complaint_id.is_(None))

    rows = db.execute(
        select(Complaint.reference_number, Complaint.title, Category.category_name,
               Complaint.status, Complaint.priority, Complaint.created_at)
        .join(Category, Complaint.category_id == Category.category_id)
        .where(*conditions)
        .order_by(Complaint.created_at.desc())
    ).all()

    lines = ["reference_number,title,category,status,priority,created_at"]
    for ref, title, category, status_value, priority, created_at in rows:
        safe_title = (title or "").replace('"', "'")
        lines.append(f'"{ref}","{safe_title}","{category}","{status_value}","{priority}",'
                     f'"{created_at.isoformat() if created_at else ""}"')
    return "\n".join(lines) + "\n"
