from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models import Category, Subscription

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/categories")
def categories(db: Annotated[Session, Depends(get_db)]):
    rows = db.scalars(select(Category).where(Category.is_active.is_(True))).all()
    return [
        {"category_id": c.category_id, "category_name": c.category_name, "description": c.description}
        for c in rows
    ]


@router.get("/plans")
def plans(db: Annotated[Session, Depends(get_db)]):
    rows = db.scalars(select(Subscription).where(Subscription.is_active.is_(True))).all()
    return [
        {
            "subscription_id": s.subscription_id,
            "plan_name": s.plan_name,
            "billing_period": s.billing_period,
            "max_users": s.max_users,
        }
        for s in rows
    ]
