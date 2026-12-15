import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_roles
from app.models import AuditLog, Category, Complaint, Organization, User
from app.schemas.orgs import DepartmentCreateIn  # noqa: F401
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/admin", tags=["admin"])


class CategoryIn(BaseModel):
    category_name: str = Field(min_length=3, max_length=100)
    description: str | None = None


class UserStatusIn(BaseModel):
    is_active: bool


@router.get("/users")
def list_users(q: str | None = None,
               user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))] = None,
               db: Annotated[Session, Depends(get_db)] = None):
    query = select(User).order_by(User.created_at.desc()).limit(200)
    if q:
        query = query.where(User.email.contains(q) | User.full_name.contains(q))
    rows = db.scalars(query).all()
    return [
        {
            "user_id": str(u.user_id),
            "full_name": u.full_name,
            "email": u.email,
            "city": u.city,
            "is_active": bool(u.is_active),
            "roles": [ur.role.role_name for ur in u.roles],
        }
        for u in rows
    ]


@router.patch("/users/{user_id}/status")
def set_user_status(user_id: uuid.UUID, payload: UserStatusIn,
                   user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
                   db: Annotated[Session, Depends(get_db)]):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    target.is_active = payload.is_active
    db.commit()
    return {"user_id": str(target.user_id), "is_active": bool(target.is_active)}


@router.get("/categories")
def list_categories(user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
                    db: Annotated[Session, Depends(get_db)]):
    rows = db.scalars(select(Category)).all()
    return [{"category_id": c.category_id, "category_name": c.category_name,
             "description": c.description, "is_active": bool(c.is_active)} for c in rows]


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryIn,
                    user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
                    db: Annotated[Session, Depends(get_db)]):
    if db.scalar(select(Category).where(Category.category_name == payload.category_name)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Category already exists.")
    category = Category(category_name=payload.category_name, description=payload.description)
    db.add(category)
    db.commit()
    db.refresh(category)
    return {"category_id": category.category_id, "category_name": category.category_name}


@router.patch("/categories/{category_id}/deactivate")
def deactivate_category(category_id: int,
                        user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
                        db: Annotated[Session, Depends(get_db)]):
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found.")
    category.is_active = False
    db.commit()
    return {"detail": "Category deactivated."}


@router.get("/audit-logs")
def audit_logs(limit: int = 100,
               user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))] = None,
               db: Annotated[Session, Depends(get_db)] = None):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)).all()
    return [
        {
            "log_id": str(l.log_id),
            "user_id": str(l.user_id) if l.user_id else None,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": str(l.entity_id) if l.entity_id else None,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in rows
    ]


@router.get("/platform-stats")
def platform_stats(user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
                   db: Annotated[Session, Depends(get_db)]):
    return {
        "users": db.scalar(select(func.count()).select_from(User)),
        "organizations": db.scalar(select(func.count()).select_from(Organization)),
        "complaints": db.scalar(select(func.count()).select_from(Complaint)),
    }
