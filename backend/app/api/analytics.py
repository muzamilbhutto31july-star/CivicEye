from typing import Annotated

from fastapi import APIRouter, Depends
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
