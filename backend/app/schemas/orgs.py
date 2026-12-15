import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class OrgRegisterIn(BaseModel):
    organization_name: str = Field(min_length=3, max_length=200)
    organization_type: str = Field(default="GOVERNMENT", max_length=100)
    city: str | None = Field(default=None, max_length=100)
    address: str | None = None
    organization_email: EmailStr | None = None
    admin_full_name: str = Field(min_length=2, max_length=150)
    admin_email: EmailStr
    admin_password: str = Field(min_length=8, max_length=128)


class OrganizationOut(BaseModel):
    organization_id: uuid.UUID
    name: str
    organization_type: str | None
    city: str | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StaffInviteIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class DepartmentCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = None


class DepartmentOut(BaseModel):
    department_id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    description: str | None

    model_config = {"from_attributes": True}
