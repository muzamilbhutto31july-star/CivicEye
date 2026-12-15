import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserRegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=30)
    city: str | None = Field(default=None, max_length=100)
    account_type: str = Field(default="CITIZEN", pattern="^(CITIZEN)$")


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class RoleOut(BaseModel):
    role_name: str
    organization_id: uuid.UUID | None = None

    model_config = {"from_attributes": True}


class UserOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: EmailStr
    phone: str | None
    city: str | None
    email_verified: bool = False
    roles: list[RoleOut] = []

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
