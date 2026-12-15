import uuid
from datetime import datetime

from pydantic import BaseModel, Field, computed_field



class LocationIn(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    address: str | None = None


class ComplaintCreateIn(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=5000)
    category_id: int | None = None
    category_name: str | None = None
    location: LocationIn


class StatusUpdateIn(BaseModel):
    status: str
    remarks: str | None = None


class AssignIn(BaseModel):
    department_id: uuid.UUID
    assigned_to: uuid.UUID | None = None


class FeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comments: str | None = None


class IncidentLinkIn(BaseModel):
    incident_id: uuid.UUID | None = None
    incident_title: str | None = Field(default=None, min_length=3, max_length=200)


class ComplaintEditIn(BaseModel):
    title: str | None = Field(default=None, min_length=5, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    category_name: str | None = Field(default=None, max_length=100)


class WithdrawIn(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class NoteIn(BaseModel):
    body: str = Field(min_length=2, max_length=2000)


class LocationOut(BaseModel):
    latitude: float
    longitude: float
    address: str | None

    model_config = {"from_attributes": True}


class ComplaintOut(BaseModel):
    complaint_id: uuid.UUID
    reference_number: str
    title: str
    description: str
    status: str
    priority: str
    category_id: int
    category_name: str
    incident_id: uuid.UUID | None
    organization_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime | None
    location: LocationOut | None = None
    is_own: bool = False
    ai: dict | None = None
    duplicates: list[dict] = []
    history: list[dict] = []

    model_config = {"from_attributes": True}


class ComplaintSummaryOut(BaseModel):
    complaint_id: uuid.UUID
    reference_number: str
    title: str
    status: str
    priority: str
    category_name: str
    created_at: datetime
    latitude: float | None = None
    longitude: float | None = None

    model_config = {"from_attributes": True}


class MapPointOut(BaseModel):
    reference_number: str
    title: str
    category_name: str
    status: str
    latitude: float
    longitude: float
