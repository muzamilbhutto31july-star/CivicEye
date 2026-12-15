from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.models import Role, User, UserRole
from app.schemas.auth import LoginIn, TokenOut, UserOut, UserRegisterIn
from app.services import audit as audit_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _user_payload(user: User) -> dict:
    roles = [
        {"role_name": ur.role.role_name, "organization_id": str(ur.organization_id) if ur.organization_id else None}
        for ur in user.roles
    ]
    return {
        "user_id": str(user.user_id),
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "city": user.city,
        "roles": roles,
    }


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterIn, db: Annotated[Session, Depends(get_db)]) -> dict:
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")

    citizen_role = db.scalar(select(Role).where(Role.role_name == "CITIZEN"))
    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        phone=payload.phone,
        city=payload.city,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.user_id, role_id=citizen_role.role_id))
    audit_service.record(db, user_id=user.user_id, action="USER_REGISTERED", entity_type="user",
                         entity_id=user.user_id, details={"account_type": payload.account_type})
    db.commit()
    db.refresh(user)
    return _user_payload(user)


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Annotated[Session, Depends(get_db)]) -> dict:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is suspended.")
    token = create_access_token(str(user.user_id))
    return {"access_token": token, "token_type": "bearer", "user": _user_payload(user)}


@router.get("/me", response_model=UserOut)
def me(user: Annotated[User, Depends(get_current_user)]) -> dict:
    return _user_payload(user)
