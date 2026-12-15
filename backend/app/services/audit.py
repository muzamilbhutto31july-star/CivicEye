import uuid

from sqlalchemy.orm import Session

from app.models import AuditLog


def record(db: Session, *, user_id: uuid.UUID | None, action: str, entity_type: str | None = None,
           entity_id: uuid.UUID | None = None, details: dict | None = None) -> None:
    """Append an audit row (SRS FR-62 / NFR-13). Caller commits."""
    db.add(AuditLog(user_id=user_id, action=action, entity_type=entity_type,
                    entity_id=entity_id, details=details))
