from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.tenant import Tenant
    from app.models.ticket_tier import TicketTier

class EventStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"


class Event(Base):
    """A tenant-owned event listed (when published) in the shared public
    marketplace. Every row carries tenant_id for isolation on the
    organizer side; marketplace reads filter on status, not tenant."""

    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("tickets_sold <= capacity", name="ck_events_sold_lte_capacity"),
        # Composite indexes tuned for the marketplace's primary filters:
        # browse-by-date, browse-by-category, browse-by-location.
        Index("ix_events_status_date", "status", "date"),
        Index("ix_events_category_date", "category", "date"),
        Index("ix_events_venue_date", "venue", "date"),
        Index("ix_events_tenant_status", "tenant_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(5000), nullable=True)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    venue: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    tickets_sold: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[EventStatus] = mapped_column(
    Enum(
        EventStatus,
        name="event_status",
        values_callable=lambda enum_cls: [e.value for e in enum_cls],
    ),
    nullable=False,
    default=EventStatus.DRAFT,
    index=True,
)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    tenant: Mapped["Tenant"] = relationship(back_populates="events")
    ticket_tiers: Mapped[list["TicketTier"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    bookings: Mapped[list["Booking"]] = relationship(back_populates="event")
