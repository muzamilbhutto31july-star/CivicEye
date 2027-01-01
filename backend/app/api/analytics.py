from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import User
from app.services import analytics

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _scope_for(user: User) -> str:
    roles = {ur.role.role_name for ur in user.roles}
    if roles & {"ORG_ADMIN", "STAFF", "SUPER_ADMIN"}:
        return "organization"
    return "citizen"


@router.get("/summary")
def summary(user: Annotated[User, Depends(get_current_user)],
            db: Annotated[Session, Depends(get_db)]):
    return analytics.summary(db, user=user, scope=_scope_for(user))


@router.get("/hotspots")
def hotspots(min_reports: int = 2,
             user: Annotated[User, Depends(get_current_user)] = None,
             db: Annotated[Session, Depends(get_db)] = None):
    return analytics.hotspots(db, min_reports=max(2, min_reports))


@router.get("/export.csv")
def export_csv(user: Annotated[User, Depends(get_current_user)],
               db: Annotated[Session, Depends(get_db)]):
    csv_text = analytics.export_csv(db, user=user, scope=_scope_for(user))
    filename = f"civiceye-{_scope_for(user)}-complaints.csv"
    return PlainTextResponse(
        csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export.pdf")
def export_pdf(user: Annotated[User, Depends(get_current_user)],
               db: Annotated[Session, Depends(get_db)]):
    from app.services.pdf_export import generate_complaint_report
    try:
        pdf_bytes = generate_complaint_report(db, user=user, scope=_scope_for(user))
    except RuntimeError as exc:
        from fastapi import HTTPException
        raise HTTPException(503, str(exc))
    filename = f"civiceye-{_scope_for(user)}-complaints.pdf"
    return Response(
        pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
