"""Notification delivery for account emails (SRS FR-02/FR-04).

The pilot has no SMTP credentials, so `send_account_email` records an in-app
notification and writes a structured log line. When an email provider is
configured, only this module changes; callers keep the same interface.
"""

from sqlalchemy.orm import Session

from app.models import Notification, User


def send_account_email(db: Session, *, user: User, subject: str, body: str) -> str:
    db.add(Notification(user_id=user.user_id, message=f"{subject}: {body}",
                        notification_type="ACCOUNT"))
    db.commit()
    print(f"[mailer:dev] to={user.email} subject={subject!r} body={body!r}", flush=True)
    return user.email
