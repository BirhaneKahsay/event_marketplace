from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.event import Event
    from app.models.ticket import Ticket

class TicketTier(Base):
    """A priced allocation bucket within an event (e.g. 'Early Bird', 'VIP').
    available_allocation is the field mutated under lock during checkout."""

    __tablename__ = "ticket_tiers"
    __table_args__ = (
        CheckConstraint("available_allocation >= 0", name="ck_tier_available_nonnegative"),
        CheckConstraint("available_allocation <= total_allocation", name="ck_tier_available_lte_total"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    total_allocation: Mapped[int] = mapped_column(Integer, nullable=False)
    available_allocation: Mapped[int] = mapped_column(Integer, nullable=False)

    event: Mapped["Event"] = relationship(back_populates="ticket_tiers")
    tickets: Mapped[list["Ticket"]] = relationship(back_populates="tier")
