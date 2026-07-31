from datetime import datetime

from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    """Note: no `tenant_id` field — the server assigns it from the
    authenticated organizer's context, never from client input."""

    title: str = Field(min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    category: str = Field(max_length=100)
    venue: str = Field(max_length=255)
    date: datetime
    capacity: int = Field(gt=0)


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    category: str | None = Field(default=None, max_length=100)
    venue: str | None = Field(default=None, max_length=255)
    date: datetime | None = None
    capacity: int | None = Field(default=None, gt=0)


class TenantRevenueSummary(BaseModel):
    tenant_id: str
    gross_sales: float
    total_commission: float
    net_payout: float
    paid_bookings_count: int
