import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import Notification, User

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("")
def my_notifications(user: Annotated[User, Depends(get_current_user)],
                      db: Annotated[Session, Depends(get_db)]):
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.user_id)
        .order_by(Notification.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            "notification_id": str(n.notification_id),
            "message": n.message,
            "type": n.notification_type,
            "is_read": bool(n.is_read),
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@router.patch("/{notification_id}/read")
def mark_read(notification_id: uuid.UUID, user: Annotated[User, Depends(get_current_user)],
              db: Annotated[Session, Depends(get_db)]):
    notification = db.get(Notification, notification_id)
    if notification is None or str(notification.user_id) != str(user.user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found.")
    notification.is_read = True
    db.commit()
    return {"detail": "Marked as read."}
