"""Pipeline B: idempotent payment settlement.

Idempotency strategy, two layers deep:
  1. Application-level guard: only a booking whose payment_status is still
     PENDING may be transitioned. A retried webhook for an already-settled
     booking is a silent no-op that returns the existing final state.
  2. Database-level guard: `bookings.gateway_transaction_ref` carries a
     UNIQUE index. If two webhook deliveries race past the application
     check simultaneously, the second INSERT/UPDATE collides on that
     constraint — we catch the IntegrityError, re-read the row, and
     return its now-settled state instead of erroring or double-minting.
"""
import hashlib
import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.booking import Booking, PaymentStatus
from app.models.ticket import Ticket
from app.schemas.booking import PaymentWebhookPayload


def _generate_qr_hash(ticket_id: uuid.UUID, booking_id: uuid.UUID) -> str:
    raw = f"{ticket_id}:{booking_id}:{secrets.token_hex(16)}"
    return hashlib.sha256(raw.encode()).hexdigest()


def process_payment_webhook(db: Session, payload: PaymentWebhookPayload) -> Booking:
    try:
        with db.begin():
            booking = db.execute(
                select(Booking).where(Booking.id == payload.booking_id).with_for_update()
            ).scalar_one_or_none()

            if booking is None:
                raise ValueError("Booking not found for webhook payload")

            if booking.payment_status != PaymentStatus.PENDING:
                # Already settled by an earlier delivery of this same
                # webhook (or a legitimate prior event) — no-op.
                return booking

            if payload.status == "success":
                booking.payment_status = PaymentStatus.PAID
                booking.gateway_transaction_ref = payload.transaction_ref
                _mint_tickets(db, booking)
            else:
                booking.payment_status = PaymentStatus.FAILED
                booking.gateway_transaction_ref = payload.transaction_ref
                _release_hold(db, booking)

            db.flush()
    except IntegrityError:
        # Lost a race on the unique gateway_transaction_ref to a
        # concurrent delivery of the same callback — re-read and return
        # the winner's final state rather than erroring.
        db.rollback()
        booking = db.execute(select(Booking).where(Booking.id == payload.booking_id)).scalar_one()
        return booking

    db.refresh(booking)
    return booking


def _mint_tickets(db: Session, booking: Booking) -> None:
    """One Ticket per unit purchased, per line item — correctly handles
    multi-tier carts (e.g. 2x General + 1x VIP mints 3 tickets total,
    each tagged with the tier it actually belongs to)."""
    for item in booking.items:
        for _ in range(item.quantity):
            ticket_id = uuid.uuid4()
            db.add(
                Ticket(
                    id=ticket_id,
                    booking_id=booking.id,
                    tier_id=item.tier_id,
                    booking_item_id=item.id,
                    qr_hash=_generate_qr_hash(ticket_id, booking.id),
                )
            )


def _release_hold(db: Session, booking: Booking) -> None:
    """On failure, give the reserved inventory back to each tier/event so
    other shoppers can purchase it."""
    from app.models.event import Event
    from app.models.ticket_tier import TicketTier

    event = db.execute(select(Event).where(Event.id == booking.event_id).with_for_update()).scalar_one_or_none()
    if event is None:
        return

    total_released = 0
    for item in booking.items:
        tier = db.execute(
            select(TicketTier).where(TicketTier.id == item.tier_id).with_for_update()
        ).scalar_one_or_none()
        if tier is None:
            continue
        tier.available_allocation = min(tier.total_allocation, tier.available_allocation + item.quantity)
        total_released += item.quantity

    event.tickets_sold = max(0, event.tickets_sold - total_released)
