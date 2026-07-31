import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.event import EventStatus


class OrganizerSummary(BaseModel):
    """Nested tenant metadata attached to every marketplace event card."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_name: str
    slug: str


class TicketTierPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    price: float
    available_allocation: int


class EventPublic(BaseModel):
    """Marketplace-facing event representation — no tenant internals
    (commission_rate, legal_details) are ever exposed here."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None
    category: str
    venue: str
    date: datetime
    capacity: int
    tickets_sold: int
    status: EventStatus
    organizer: OrganizerSummary
    ticket_tiers: list[TicketTierPublic] = Field(default_factory=list)


class EventSearchParams(BaseModel):
    q: str | None = None
    category: str | None = None
    venue: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
