"""Complaint lifecycle service: creation, tracking, workflow, AI advice."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AIAnalysis,
    Assignment,
    Category,
    Complaint,
    ComplaintImage,
    Feedback,
    Incident,
    InternalNote,
    Location,
    Notification,
    StatusHistory,
    User,
)
from app.services import ai_service
from app.services import audit as audit_service


def _reference_number(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    base = db.scalar(select(func.count()).select_from(Complaint)) or 0
    for attempt in range(base + 1, base + 50):
        candidate = f"CE-{year}-{attempt:05d}"
        if not db.scalar(select(Complaint.complaint_id).where(Complaint.reference_number == candidate)):
            return candidate
    raise RuntimeError("Unable to allocate a complaint reference number")


def _roles_of(user: User) -> set[str]:
    return {ur.role.role_name for ur in user.roles}


def _org_ids_of(user: User) -> set[uuid.UUID]:
    return {
        ur.organization_id
        for ur in user.roles
        if ur.organization_id is not None and ur.role.role_name in ("ORG_ADMIN", "STAFF")
    }


def create_complaint(db: Session, *, user: User, payload) -> Complaint:
    category = _resolve_category(db, payload.category_id, payload.category_name)
    complaint = Complaint(
        reference_number=_reference_number(db),
        user_id=user.user_id,
        category_id=category.category_id,
        title=payload.title,
        description=payload.description,
        status="SUBMITTED",
    )
    db.add(complaint)
    db.flush()

    db.add(Location(
        complaint_id=complaint.complaint_id,
        latitude=payload.location.latitude,
        longitude=payload.location.longitude,
        address=payload.location.address,
    ))
    db.add(StatusHistory(complaint_id=complaint.complaint_id, changed_by=user.user_id,
                         old_status=None, new_status="SUBMITTED",
                         remarks="Complaint submitted by citizen."))
    db.add(Notification(user_id=user.user_id, complaint_id=complaint.complaint_id,
                        message=f"Complaint {complaint.reference_number} submitted successfully.",
                        notification_type="SUBMISSION"))

    analysis = run_ai_analysis(db, complaint=complaint, category=category)
    _persist_analysis(db, complaint_id=complaint.complaint_id, analysis=analysis)

    audit_service.record(db, user_id=user.user_id, action="COMPLAINT_SUBMITTED",
                         entity_type="complaint", entity_id=complaint.complaint_id,
                         details={"reference": complaint.reference_number})
    db.commit()
    db.refresh(complaint)
    return complaint


def _resolve_category(db: Session, category_id: int | None, category_name: str | None) -> Category:
    if category_id is not None:
        category = db.get(Category, category_id)
        if category and category.is_active:
            return category
    if category_name:
        category = db.scalar(select(Category).where(
            func.lower(Category.category_name) == category_name.strip().lower()))
        if category:
            return category
    raise ValueError("Unknown or inactive category. Use GET /api/categories.")


def run_ai_analysis(db: Session, *, complaint: Complaint, category: Category | None = None) -> dict:
    classification = ai_service.suggest_category(f"{complaint.title}. {complaint.description}")
    severity = ai_service.estimate_severity(
        category=(category.category_name if category else None) or classification["predicted_category"],
        description=complaint.description,
    )
    duplicates = duplicate_candidates(db, complaint=complaint)
    top_duplicate = duplicates[0]["score"] if duplicates else 0.0
    return {
        "classification": classification,
        "severity": severity,
        "duplicate_score": top_duplicate,
        "duplicates": duplicates,
    }


def _persist_analysis(db: Session, *, complaint_id: uuid.UUID, analysis: dict) -> None:
    db.add(AIAnalysis(
        complaint_id=complaint_id,
        predicted_category=analysis["classification"]["predicted_category"],
        severity_score=analysis["severity"]["severity_score"],
        duplicate_score=analysis.get("duplicate_score", 0),
        model_version=analysis["classification"]["model_version"],
        analysis_result=analysis,
    ))


def duplicate_candidates(db: Session, *, complaint: Complaint, limit: int = 5) -> list[dict]:
    """Advisory duplicate suggestions; never auto-rejects (FR-19)."""
    location = db.scalar(select(Location).where(Location.complaint_id == complaint.complaint_id))
    rows = db.execute(
        select(Complaint, Location, Category)
        .join(Location, Location.complaint_id == Complaint.complaint_id, isouter=True)
        .join(Category, Category.category_id == Complaint.category_id)
        .where(Complaint.complaint_id != complaint.complaint_id)
        .where(Complaint.status.notin_(("REJECTED", "CLOSED", "WITHDRAWN")))
        .order_by(Complaint.created_at.desc())
        .limit(200)
    ).all()

    candidates = []
    current_category = db.get(Category, complaint.category_id)
    for other, other_loc, other_cat in rows:
        if location is None or other_loc is None:
            continue
        result = ai_service.score_duplicate(
            new_title=complaint.title, new_description=complaint.description,
            new_category=current_category.category_name if current_category else None,
            new_lat=location.latitude, new_lon=location.longitude,
            existing_title=other.title, existing_description=other.description,
            existing_category=other_cat.category_name,
            existing_lat=other_loc.latitude, existing_lon=other_loc.longitude,
            existing_created_at=other.created_at,
        )
        if result["verdict"] != "UNRELATED":
            candidates.append({
                "complaint_id": str(other.complaint_id),
                "reference_number": other.reference_number,
                "title": other.title,
                "status": other.status,
                "score": result["duplicate_score"],
                "verdict": result["verdict"],
                "components": result["components"],
            })
    candidates.sort(key=lambda c: c["score"], reverse=True)
    return candidates[:limit]


def complaint_detail(db: Session, *, complaint: Complaint, viewer: User | None = None) -> dict:
    location = db.scalar(select(Location).where(Location.complaint_id == complaint.complaint_id))
    category = db.get(Category, complaint.category_id)
    latest = db.scalar(
        select(AIAnalysis)
        .where(AIAnalysis.complaint_id == complaint.complaint_id)
        .order_by(AIAnalysis.analyzed_at.desc())
    )
    history = db.scalars(
        select(StatusHistory)
        .where(StatusHistory.complaint_id == complaint.complaint_id)
        .order_by(StatusHistory.changed_at.asc())
    ).all()

    return {
        "complaint_id": str(complaint.complaint_id),
        "reference_number": complaint.reference_number,
        "title": complaint.title,
        "description": complaint.description,
        "status": complaint.status,
        "priority": complaint.priority,
        "category_id": complaint.category_id,
        "category_name": category.category_name if category else "",
        "incident_id": str(complaint.incident_id) if complaint.incident_id else None,
        "organization_id": str(complaint.organization_id) if complaint.organization_id else None,
        "created_at": complaint.created_at.isoformat() if complaint.created_at else None,
        "updated_at": complaint.updated_at.isoformat() if complaint.updated_at else None,
        "location": {
            "latitude": location.latitude, "longitude": location.longitude,
            "address": location.address,
        } if location else None,
        "is_own": bool(viewer and str(viewer.user_id) == str(complaint.user_id)),
        "ai": latest.analysis_result if latest and latest.analysis_result else None,
        "duplicates": duplicate_candidates(db, complaint=complaint),
        "evidence": resolution_evidence(db, complaint=complaint),
        "internal_notes": internal_notes(db, complaint=complaint)
        if viewer and {"ORG_ADMIN", "STAFF", "SUPER_ADMIN"} & _roles_of(viewer)
        else [],
        "history": [
            {
                "old_status": h.old_status, "new_status": h.new_status,
                "remarks": h.remarks,
                "changed_at": h.changed_at.isoformat() if h.changed_at else None,
            }
            for h in history
        ],
    }


def update_status(db: Session, *, complaint: Complaint, user: User, target: str, remarks: str | None) -> Complaint:
    from app.services.workflow import check_transition, InvalidTransition

    try:
        check_transition(complaint.status, target, _roles_of(user))
    except InvalidTransition as exc:
        raise ValueError(exc.message)

    if target == "REOPENED" and str(complaint.user_id) != str(user.user_id) \
            and "ORG_ADMIN" not in _roles_of(user) and "SUPER_ADMIN" not in _roles_of(user):
        raise ValueError("Only the submitting citizen or organization staff may reopen a complaint.")

    if target == "WITHDRAWN" and complaint.status in ("SUBMITTED", "UNDER_REVIEW") \
            and str(complaint.user_id) != str(user.user_id) \
            and "SUPER_ADMIN" not in _roles_of(user):
        raise ValueError("Only the submitting citizen may withdraw a complaint before resolution.")

    old = complaint.status
    complaint.status = target
    complaint.updated_at = datetime.now(timezone.utc)
    db.add(StatusHistory(complaint_id=complaint.complaint_id, changed_by=user.user_id,
                         old_status=old, new_status=target, remarks=remarks))
    db.add(Notification(
        user_id=complaint.user_id, complaint_id=complaint.complaint_id,
        message=f"Complaint {complaint.reference_number} is now {target.replace('_', ' ').title()}.",
        notification_type="STATUS",
    ))

    # Send email notification to the citizen who submitted this complaint
    citizen = db.get(User, complaint.user_id)
    if citizen and citizen.email:
        from app.services.mailer import send_status_notification
        send_status_notification(db, user=citizen, reference=complaint.reference_number,
                                 old_status=old, new_status=target)

    audit_service.record(db, user_id=user.user_id, action="COMPLAINT_STATUS_CHANGED",
                         entity_type="complaint", entity_id=complaint.complaint_id,
                         details={"from": old, "to": target, "remarks": remarks})
    db.commit()
    db.refresh(complaint)
    return complaint


def assign_complaint(db: Session, *, complaint: Complaint, user: User, payload) -> Complaint:
    from app.models import Department

    department = db.get(Department, payload.department_id)
    if department is None:
        raise ValueError("Department not found.")

    org_ids = _org_ids_of(user)
    if "SUPER_ADMIN" not in _roles_of(user) and str(department.organization_id) not in {str(o) for o in org_ids}:
        raise ValueError("Department does not belong to your organization.")

    if complaint.status not in ("VERIFIED", "ASSIGNED", "REOPENED"):
        raise ValueError("Complaint must be verified before assignment.")

    db.add(Assignment(
        complaint_id=complaint.complaint_id,
        department_id=payload.department_id,
        assigned_to=payload.assigned_to,
        assigned_by=user.user_id,
    ))
    complaint.organization_id = department.organization_id
    complaint.status = "ASSIGNED"
    complaint.updated_at = datetime.now(timezone.utc)
    db.add(StatusHistory(complaint_id=complaint.complaint_id, changed_by=user.user_id,
                         old_status=None, new_status="ASSIGNED",
                         remarks="Assigned to department."))
    if payload.assigned_to:
        assigned_staff = db.get(User, payload.assigned_to)
        department_name = db.get(Department, payload.department_id).name if db.get(Department, payload.department_id) else "your department"
        db.add(Notification(user_id=payload.assigned_to, complaint_id=complaint.complaint_id,
                             message=f"You were assigned complaint {complaint.reference_number}.",
                             notification_type="ASSIGNMENT"))
        if assigned_staff:
            from app.services.mailer import send_assignment_notification
            send_assignment_notification(db, user=assigned_staff,
                                         reference=complaint.reference_number,
                                         department=department_name)
    db.add(Notification(user_id=complaint.user_id, complaint_id=complaint.complaint_id,
                        message=f"Complaint {complaint.reference_number} was assigned for action.",
                        notification_type="STATUS"))
    audit_service.record(db, user_id=user.user_id, action="COMPLAINT_ASSIGNED",
                         entity_type="complaint", entity_id=complaint.complaint_id,
                         details={"department_id": str(payload.department_id),
                                   "assigned_to": str(payload.assigned_to) if payload.assigned_to else None})
    db.commit()
    db.refresh(complaint)
    return complaint


def link_incident(db: Session, *, complaint: Complaint, user: User, payload) -> Complaint:
    if "ORG_ADMIN" not in _roles_of(user) and "SUPER_ADMIN" not in _roles_of(user):
        raise ValueError("Only organization administrators may group complaints into incidents.")

    if payload.incident_id:
        incident = db.get(Incident, payload.incident_id)
        if incident is None:
            raise ValueError("Incident not found.")
    else:
        incident = Incident(title=payload.incident_title or complaint.title,
                            description=complaint.description)
        db.add(incident)
        db.flush()

    complaint.incident_id = incident.incident_id
    audit_service.record(db, user_id=user.user_id, action="COMPLAINT_LINKED_TO_INCIDENT",
                         entity_type="complaint", entity_id=complaint.complaint_id,
                         details={"incident_id": str(incident.incident_id)})
    db.commit()
    db.refresh(complaint)
    return complaint


def submit_feedback(db: Session, *, complaint: Complaint, user: User, payload) -> None:
    existing = db.scalar(select(Feedback).where(
        Feedback.complaint_id == complaint.complaint_id, Feedback.user_id == user.user_id))
    if complaint.status not in ("RESOLVED", "CLOSED"):
        raise ValueError("Feedback is only collected after resolution.")
    if existing:
        existing.rating = payload.rating
        existing.comments = payload.comments
    else:
        db.add(Feedback(complaint_id=complaint.complaint_id, user_id=user.user_id,
                        rating=payload.rating, comments=payload.comments))
    db.commit()


def attach_image(db: Session, *, complaint: Complaint, url: str, image_type: str = "BEFORE") -> ComplaintImage:
    image = ComplaintImage(complaint_id=complaint.complaint_id, image_url=url, image_type=image_type)
    db.add(image)
    db.commit()
    return image


def edit_complaint(db: Session, *, complaint: Complaint, user: User, payload) -> Complaint:
    """Citizen editing is allowed only while a complaint is SUBMITTED (FR-15)."""
    if complaint.status not in ("SUBMITTED",):
        raise ValueError("Only submitted complaints can be edited.")
    if str(complaint.user_id) != str(user.user_id) and "SUPER_ADMIN" not in _roles_of(user):
        raise ValueError("Only the submitting citizen can edit this complaint.")

    if payload.title:
        complaint.title = payload.title
    if payload.description:
        complaint.description = payload.description
    if payload.category_name:
        category = _resolve_category(db, None, payload.category_name)
        complaint.category_id = category.category_id
    complaint.updated_at = datetime.now(timezone.utc)
    audit_service.record(db, user_id=user.user_id, action="COMPLAINT_EDITED",
                         entity_type="complaint", entity_id=complaint.complaint_id,
                         details={"title": complaint.title})
    db.commit()
    db.refresh(complaint)
    return complaint


def withdraw_complaint(db: Session, *, complaint: Complaint, user: User, reason: str | None) -> Complaint:
    return update_status(db, complaint=complaint, user=user, target="WITHDRAWN",
                         remarks=reason or "Complaint withdrawn before resolution.")


def add_internal_note(db: Session, *, complaint: Complaint, user: User, body: str) -> None:
    db.add(InternalNote(complaint_id=complaint.complaint_id, created_by=user.user_id, body=body))
    audit_service.record(db, user_id=user.user_id, action="INTERNAL_NOTE_ADDED",
                         entity_type="complaint", entity_id=complaint.complaint_id)
    db.commit()


def internal_notes(db: Session, *, complaint: Complaint) -> list[dict]:
    rows = db.scalars(
        select(InternalNote)
        .where(InternalNote.complaint_id == complaint.complaint_id)
        .order_by(InternalNote.created_at.asc())
    ).all()
    return [
        {"note_id": str(n.note_id), "body": n.body,
         "created_by": str(n.created_by),
         "created_at": n.created_at.isoformat() if n.created_at else None}
        for n in rows
    ]


def resolution_evidence(db: Session, *, complaint: Complaint) -> list[dict]:
    rows = db.scalars(
        select(ComplaintImage)
        .where(ComplaintImage.complaint_id == complaint.complaint_id)
        .order_by(ComplaintImage.uploaded_at.asc())
    ).all()
    return [
        {"image_url": image.image_url, "image_type": image.image_type,
         "uploaded_at": image.uploaded_at.isoformat() if image.uploaded_at else None}
        for image in rows
    ]
