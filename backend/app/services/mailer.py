"""Email delivery service (SRS FR-43 to FR-47).

Delivery strategy (priority order):
1. If SMTP_HOST is set in env → send via SMTP (Gmail, Mailtrap, etc.)
2. Otherwise → record an in-app notification and print to log (dev mode).

Environment variables:
    SMTP_HOST        SMTP server hostname  (e.g. smtp.gmail.com or sandbox.smtp.mailtrap.io)
    SMTP_PORT        Port (default 587)
    SMTP_USER        SMTP username
    SMTP_PASSWORD    SMTP password / app password
    SMTP_FROM        From address (default: no-reply@civiceye.app)

For Gmail:   SMTP_HOST=smtp.gmail.com  SMTP_USER=you@gmail.com  SMTP_PASSWORD=<app-password>
For Mailtrap: SMTP_HOST=sandbox.smtp.mailtrap.io  SMTP_PORT=587  SMTP_USER=<token>  SMTP_PASSWORD=<token>
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from sqlalchemy.orm import Session

from app.models import Notification, User

_SMTP_HOST = os.getenv("SMTP_HOST", "")
_SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
_SMTP_USER = os.getenv("SMTP_USER", "")
_SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
_SMTP_FROM = os.getenv("SMTP_FROM", "no-reply@civiceye.app")


def _html_email(subject: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"/></head>
<body style="font-family:sans-serif;color:#1e293b;padding:24px;max-width:600px">
  <h2 style="color:#1e51b4">CivicEye</h2>
  <h3>{subject}</h3>
  <p style="line-height:1.6">{body.replace(chr(10),'<br/>')}</p>
  <hr style="border:none;border-top:1px solid #e2e8f0;margin:24px 0"/>
  <p style="font-size:12px;color:#94a3b8">CivicEye · Shikarpur, Sindh, Pakistan<br/>
  AI outputs are advisory. People make the final decisions.</p>
</body></html>"""


def _send_smtp(to: str, subject: str, body: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = _SMTP_FROM
    msg["To"] = to
    msg.attach(MIMEText(body, "plain"))
    msg.attach(MIMEText(_html_email(subject, body), "html"))
    with smtplib.SMTP(_SMTP_HOST, _SMTP_PORT, timeout=15) as server:
        server.ehlo()
        server.starttls()
        server.login(_SMTP_USER, _SMTP_PASSWORD)
        server.sendmail(_SMTP_FROM, [to], msg.as_string())


def send_account_email(db: Session, *, user: User, subject: str, body: str) -> str:
    """Send an account-related email and record an in-app notification."""
    db.add(Notification(user_id=user.user_id, message=f"{subject}: {body}",
                        notification_type="ACCOUNT"))
    db.commit()

    if _SMTP_HOST and _SMTP_USER:
        try:
            _send_smtp(user.email, subject, body)
            print(f"[mailer:smtp] sent to {user.email!r} subject={subject!r}", flush=True)
        except Exception as exc:
            print(f"[mailer:smtp] FAILED to {user.email!r}: {exc}", flush=True)
    else:
        print(f"[mailer:dev]  to={user.email!r} subject={subject!r}\n{body}", flush=True)

    return user.email


def send_status_notification(db: Session, *, user: User, reference: str,
                              old_status: str | None, new_status: str) -> None:
    """Notify a citizen that their complaint status changed (FR-44/46)."""
    subject = f"CivicEye update — {reference}"
    readable = new_status.replace("_", " ").title()
    body = (
        f"Your complaint {reference} is now: {readable}.\n\n"
        "Sign in at http://localhost:3000 to view the full timeline and next steps."
    )
    send_account_email(db, user=user, subject=subject, body=body)


def send_assignment_notification(db: Session, *, user: User,
                                  reference: str, department: str) -> None:
    """Notify assigned staff (FR-45)."""
    subject = f"CivicEye — complaint assigned to you: {reference}"
    body = (
        f"You have been assigned complaint {reference} in the {department} department.\n\n"
        "Sign in at http://localhost:3000 to review and begin work."
    )
    send_account_email(db, user=user, subject=subject, body=body)
