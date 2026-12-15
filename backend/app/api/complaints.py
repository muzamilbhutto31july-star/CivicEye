import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import and_, false, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import get_current_user, org_ids_for, require_roles
from app.models import Assignment, Complaint, Department, Location, User
from app.schemas.complaints import (
    AssignIn,
    ComplaintCreateIn,
    ComplaintEditIn,
    FeedbackIn,
    IncidentLinkIn,
    NoteIn,
    StatusUpdateIn,
    WithdrawIn,
)
from app.services import complaints as complaint_service
from app.services import audit as audit_service

router = APIRouter(prefix="/api/complaints", tags=["complaints"])


def _role_set(user: User) -> set[str]:
    return {ur.role.role_name for ur in user.roles}


def _get_complaint_or_404(db: Session, reference: str) -> Complaint:
    complaint = db.scalar(select(Complaint).where(Complaint.reference_number == reference))
    if complaint is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Complaint not found.")
    return complaint


INTAKE_STATUSES = ("SUBMITTED", "UNDER_REVIEW", "VERIFIED")
PENDING_STATUSES = INTAKE_STATUSES  # naming kept for earlier references


def _ensure_access(db: Session, complaint: Complaint, user: User) -> None:
    roles = _role_set(user)
    if "SUPER_ADMIN" in roles:
        return
    if str(complaint.user_id) == str(user.user_id):
        return
    orgs = org_ids_for(user)
    if "ORG_ADMIN" in roles and complaint.organization_id is None \
            and complaint.status in PENDING_STATUSES:
        # Pilot intake queue: unassigned reports await verification by an
        # active organization administrator (SRS UC-04 precondition).
        return
    if ("ORG_ADMIN" in roles or "STAFF" in roles) and complaint.organization_id \
            and complaint.organization_id in orgs:
        return
    raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot access this complaint.")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_complaint(payload: ComplaintCreateIn,
                     user: Annotated[User, Depends(require_roles("CITIZEN", "ORG_ADMIN", "STAFF", "SUPER_ADMIN"))],
                     db: Annotated[Session, Depends(get_db)]):
    try:
        complaint = complaint_service.create_complaint(db, user=user, payload=payload)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    return complaint_service.complaint_detail(db, complaint=complaint, viewer=user)


@router.get("")
def list_complaints(status_filter: str | None = None, category_id: int | None = None,
                     user: Annotated[User, Depends(get_current_user)] = None,
                     db: Annotated[Session, Depends(get_db)] = None):
    roles = _role_set(user)
    query = select(Complaint).order_by(Complaint.created_at.desc()).limit(200)
    if "CITIZEN" in roles and not (roles & {"ORG_ADMIN", "STAFF", "SUPER_ADMIN"}):
        query = query.where(Complaint.user_id == user.user_id)
    elif "STAFF" in roles and "ORG_ADMIN" not in roles and "SUPER_ADMIN" not in roles:
        orgs = list(org_ids_for(user))
        query = query.where(Complaint.organization_id.in_(orgs)) if orgs else query.where(
            Complaint.complaint_id.is_(None))
    elif "ORG_ADMIN" in roles or "SUPER_ADMIN" in roles:
        if "SUPER_ADMIN" not in roles:
            orgs = list(org_ids_for(user))
            query = query.where(
                or_(
                    Complaint.organization_id.in_(orgs) if orgs else false(),
                    and_(Complaint.organization_id.is_(None),
                         Complaint.status.in_(INTAKE_STATUSES)),
                )
            )
    if status_filter:
        query = query.where(Complaint.status == status_filter)
    if category_id:
        query = query.where(Complaint.category_id == category_id)

    rows = db.scalars(query).all()
    out = []
    for c in rows:
        loc = db.scalar(select(Location).where(Location.complaint_id == c.complaint_id))
        out.append({
            "complaint_id": str(c.complaint_id),
            "reference_number": c.reference_number,
            "title": c.title,
            "status": c.status,
            "priority": c.priority,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "latitude": loc.latitude if loc else None,
            "longitude": loc.longitude if loc else None,
        })
    return out


@router.get("/public/map")
def public_map(db: Annotated[Session, Depends(get_db)]):
    """Public problem map: no personal data is exposed (SRS NFR-12)."""
    rows = db.execute(
        select(Complaint.reference_number, Complaint.title, Complaint.status,
               Complaint.category_id, Location.latitude, Location.longitude)
        .join(Location, Location.complaint_id == Complaint.complaint_id)
        .where(Complaint.status.notin_(("REJECTED", "WITHDRAWN")))
    ).all()
    from app.models import Category
    categories = {c.category_id: c.category_name for c in db.scalars(select(Category))}
    return [
        {
            "reference_number": ref, "title": title, "status": st,
            "category_name": categories.get(cat_id, "Other"),
            "latitude": lat, "longitude": lon,
        }
        for ref, title, st, cat_id, lat, lon in rows
    ]


@router.get("/{reference}")
def complaint_detail(reference: str, user: Annotated[User, Depends(get_current_user)],
                     db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    return complaint_service.complaint_detail(db, complaint=complaint, viewer=user)


@router.patch("/{reference}/status")
def update_status(reference: str, payload: StatusUpdateIn,
                  user: Annotated[User, Depends(get_current_user)],
                  db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    try:
        complaint_service.update_status(db, complaint=complaint, user=user,
                                        target=payload.status, remarks=payload.remarks)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return complaint_service.complaint_detail(db, complaint=complaint, viewer=user)


@router.post("/{reference}/assign")
def assign(reference: str, payload: AssignIn,
           user: Annotated[User, Depends(require_roles("ORG_ADMIN", "SUPER_ADMIN"))],
           db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    try:
        complaint_service.assign_complaint(db, complaint=complaint, user=user, payload=payload)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return complaint_service.complaint_detail(db, complaint=complaint, viewer=user)


@router.post("/{reference}/incident")
def link_incident(reference: str, payload: IncidentLinkIn,
                  user: Annotated[User, Depends(require_roles("ORG_ADMIN", "SUPER_ADMIN"))],
                  db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    try:
        complaint_service.link_incident(db, complaint=complaint, user=user, payload=payload)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return complaint_service.complaint_detail(db, complaint=complaint, viewer=user)


@router.post("/{reference}/feedback", status_code=status.HTTP_201_CREATED)
def feedback(reference: str, payload: FeedbackIn,
             user: Annotated[User, Depends(get_current_user)],
             db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    if str(complaint.user_id) != str(user.user_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the submitting citizen can leave feedback.")
    try:
        complaint_service.submit_feedback(db, complaint=complaint, user=user, payload=payload)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return {"detail": "Feedback recorded."}


@router.post("/{reference}/reopen")
def reopen(reference: str, user: Annotated[User, Depends(get_current_user)],
           db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    if str(complaint.user_id) != str(user.user_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the submitting citizen can reopen a complaint.")
    try:
        complaint_service.update_status(db, complaint=complaint, user=user, target="REOPENED",
                                        remarks="Citizen reports the problem persists.")
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return complaint_service.complaint_detail(db, complaint=complaint, viewer=user)


@router.put("/{reference}")
def edit_complaint(reference: str, payload: ComplaintEditIn,
                  user: Annotated[User, Depends(get_current_user)],
                  db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    try:
        complaint_service.edit_complaint(db, complaint=complaint, user=user, payload=payload)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return complaint_service.complaint_detail(db, complaint=complaint, viewer=user)


@router.post("/{reference}/withdraw")
def withdraw(reference: str, payload: WithdrawIn | None = None,
             user: Annotated[User, Depends(get_current_user)] = None,
             db: Annotated[Session, Depends(get_db)] = None):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    try:
        complaint_service.withdraw_complaint(db, complaint=complaint, user=user,
                                             reason=payload.reason if payload else None)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return complaint_service.complaint_detail(db, complaint=complaint, viewer=user)


@router.get("/{reference}/notes")
def list_notes(reference: str,
              user: Annotated[User, Depends(require_roles("ORG_ADMIN", "STAFF", "SUPER_ADMIN"))],
              db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    return complaint_service.internal_notes(db, complaint=complaint)


@router.post("/{reference}/notes", status_code=status.HTTP_201_CREATED)
def add_note(reference: str, payload: NoteIn,
             user: Annotated[User, Depends(require_roles("ORG_ADMIN", "STAFF", "SUPER_ADMIN"))],
             db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    complaint_service.add_internal_note(db, complaint=complaint, user=user, body=payload.body)
    return {"detail": "Note added."}


@router.post("/{reference}/images", status_code=status.HTTP_201_CREATED)
def upload_image(reference: str, image: UploadFile = File(...),
                 image_type: str = "BEFORE",
                 user: Annotated[User, Depends(get_current_user)] = None,
                 db: Annotated[Session, Depends(get_db)] = None):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)

    settings = get_settings()
    content_type = image.content_type or ""
    if content_type not in settings.allowed_image_types:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                            f"Allowed formats: {', '.join(settings.allowed_image_types)}")
    data = image.file.read()
    if len(data) > settings.max_image_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Image exceeds the size limit.")

    from app.core.paths import IMAGE_STORAGE_DIR
    IMAGE_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    ext = settings.allowed_image_types[content_type]
    filename = f"{complaint.reference_number}-{uuid.uuid4().hex[:8]}.{ext}"
    path = IMAGE_STORAGE_DIR / filename
    path.write_bytes(data)

    complaint_service.attach_image(db, complaint=complaint, url=f"/media/{filename}",
                                  image_type=image_type if image_type in ("BEFORE", "AFTER", "OTHER") else "OTHER")
    audit_service.record(db, user_id=user.user_id, action="COMPLAINT_IMAGE_UPLOADED",
                         entity_type="complaint", entity_id=complaint.complaint_id,
                         details={"type": image_type, "bytes": len(data)})
    db.commit()
    return {"image_url": f"/media/{filename}", "image_type": image_type}


@router.get("/{reference}/duplicates")
def duplicates(reference: str, user: Annotated[User, Depends(require_roles("ORG_ADMIN", "STAFF", "SUPER_ADMIN"))],
               db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    return complaint_service.duplicate_candidates(db, complaint=complaint, limit=10)


@router.get("/{reference}/departments")
def assignable_departments(reference: str,
                           user: Annotated[User, Depends(require_roles("ORG_ADMIN", "SUPER_ADMIN"))],
                           db: Annotated[Session, Depends(get_db)]):
    complaint = _get_complaint_or_404(db, reference)
    _ensure_access(db, complaint, user)
    orgs = list(org_ids_for(user))
    rows = db.scalars(select(Department).where(Department.organization_id.in_(orgs))).all() \
        if orgs and "SUPER_ADMIN" not in _role_set(user) else db.scalars(select(Department)).all()
    assignments = db.scalars(select(Assignment).where(Assignment.complaint_id == complaint.complaint_id)).all()
    assigned = {str(a.department_id) for a in assignments}
    return [
        {"department_id": str(d.department_id), "name": d.name,
         "organization_id": str(d.organization_id),
         "already_assigned": str(d.department_id) in assigned}
        for d in rows
    ]
