from datetime import datetime, timedelta, timezone
from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy import select
from sqlalchemy.orm import Session

from pydantic import BaseModel, EmailStr, Field

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.security import (
    create_access_token,
    decode_purpose_token,
    hash_password,
    hash_token,
    make_purpose_token,
    verify_password,
)
from app.models import Role, User, UserRole
from app.schemas.auth import LoginIn, TokenOut, UserOut, UserRegisterIn
from app.services import audit as audit_service
from app.services import mailer


class VerifyRequestIn(BaseModel):
    email: EmailStr


class VerifyConfirmIn(BaseModel):
    token: str


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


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
        "email_verified": bool(user.email_verified),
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


@router.post("/verify/request")
def request_verification(payload: VerifyRequestIn, db: Annotated[Session, Depends(get_db)]):
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or user.email_verified:
        # Do not reveal whether an account exists.
        return {"detail": "If the account exists and is unverified, verification instructions were sent."}
    token = make_purpose_token("email_verify", str(user.user_id), minutes=60 * 24)
    mailer.send_account_email(
        db, user=user, subject="Verify your CivicEye account",
        body=f"Open http://localhost:3000/verify?token={token} to verify your account.",
    )
    # Dev-mode echo: without SMTP the token can only be recovered from the
    # notification/log. Remove this field when an email provider is configured.
    return {"detail": "Verification instructions sent.", "dev_token": token}


@router.post("/verify")
def confirm_verification(payload: VerifyConfirmIn, db: Annotated[Session, Depends(get_db)]):
    try:
        subject = decode_purpose_token(payload.token, "email_verify")
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired verification token.")
    user = db.get(User, uuid.UUID(subject))
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Account not found.")
    user.email_verified = True
    audit_service.record(db, user_id=user.user_id, action="EMAIL_VERIFIED",
                         entity_type="user", entity_id=user.user_id)
    db.commit()
    return {"detail": "Email verified."}


@router.post("/password/forgot")
def forgot_password(payload: ForgotPasswordIn, db: Annotated[Session, Depends(get_db)]):
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None:
        return {"detail": "If the account exists, password reset instructions were sent."}
    token = make_purpose_token("password_reset", str(user.user_id), minutes=30)
    user.reset_token_hash = hash_token(token)
    user.reset_token_expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    db.commit()
    mailer.send_account_email(
        db, user=user, subject="Reset your CivicEye password",
        body=f"Open http://localhost:3000/reset?token={token} to choose a new password.",
    )
    return {"detail": "Password reset instructions sent.", "dev_token": token}


def _naive_utc(value):
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


@router.post("/password/reset")
def reset_password(payload: ResetPasswordIn, db: Annotated[Session, Depends(get_db)]):
    user = db.scalar(select(User).where(User.reset_token_hash == hash_token(payload.token)))
    if user is None or user.reset_token_expires is None \
            or _naive_utc(user.reset_token_expires) < datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired reset token.")
    user.password_hash = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires = None
    audit_service.record(db, user_id=user.user_id, action="PASSWORD_RESET",
                         entity_type="user", entity_id=user.user_id)
    db.commit()
    return {"detail": "Password updated. You can sign in with the new password."}

