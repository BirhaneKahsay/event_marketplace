"""Pipeline A: high-concurrency marketplace ticket reservation, supporting
multi-tier carts (e.g. 2x General + 1x VIP in one checkout).

Design goals:
  * Two shoppers racing for the last seats of the SAME tier must never both
    succeed (correctness under concurrency).
  * A stampede on Tenant X's sold-out event must impose zero contention on
    Tenant Y's checkout traffic (tenant isolation under load).
  * A cart spanning multiple tiers must never deadlock against another
    cart that locks the same tiers in a different order.

How: short Redis locks keyed by `tier_id` serialize writers per tier
(cheap, fast-fail under contention). Inside the lock(s) we open a DB
transaction and re-verify availability with `SELECT ... FOR UPDATE` on
each tier row — the DB row lock is the actual correctness guarantee.
Both the Redis locks and the DB row locks are acquired in a canonical
order (sorted by tier_id) so two multi-tier carts can never deadlock
against each other.
"""
import uuid
from contextlib import ExitStack
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.redis_client import TierLockBusy, tier_inventory_lock
from app.models.booking import Booking, PaymentStatus
from app.models.booking_item import BookingItem
from app.models.event import Event, EventStatus
from app.models.ticket_tier import TicketTier
from app.schemas.booking import ReservationItem

settings = get_settings()


def reserve_tickets(db: Session, *, user_id: uuid.UUID, event_id: uuid.UUID, items: list[ReservationItem]) -> Booking:
    # Canonical order eliminates lock-ordering deadlocks between concurrent
    # multi-tier carts that happen to overlap on two or more tiers.
    ordered_items = sorted(items, key=lambda item: str(item.tier_id))

    try:
        with ExitStack() as stack:
            for item in ordered_items:
                stack.enter_context(tier_inventory_lock(str(item.tier_id)))
            return _reserve_within_lock(db, user_id=user_id, event_id=event_id, items=ordered_items)
    except TierLockBusy as exc:
        # Fail fast under contention rather than queueing indefinitely —
        # the client can retry; this never blocks other tiers/tenants.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="One or more selected ticket tiers are under high demand, please try again in a moment.",
        ) from exc


def _reserve_within_lock(db: Session, *, user_id: uuid.UUID, event_id: uuid.UUID, items: list[ReservationItem]) -> Booking:
    with db.begin():
        event = db.execute(select(Event).where(Event.id == event_id).with_for_update()).scalar_one_or_none()
        if event is None or event.status != EventStatus.PUBLISHED:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Event is not open for booking")

        total_amount = Decimal("0")
        total_quantity = 0
        line_items: list[tuple[TicketTier, int]] = []

        for item in items:
            # Row-level lock on just this tier: FOR UPDATE blocks only
            # concurrent writers to THIS tier's row, not the whole
            # ticket_tiers table, so other tenants' checkouts (and other
            # tiers of the same event) are unaffected.
            tier = db.execute(
                select(TicketTier)
                .where(TicketTier.id == item.tier_id, TicketTier.event_id == event_id)
                .with_for_update()
            ).scalar_one_or_none()

            if tier is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket tier not found")
            if tier.available_allocation < item.quantity:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Not enough tickets available for tier '{tier.name}'",
                )

            tier.available_allocation -= item.quantity
            total_amount += Decimal(str(tier.price)) * item.quantity
            total_quantity += item.quantity
            line_items.append((tier, item.quantity))

        event.tickets_sold += total_quantity

        commission = (total_amount * Decimal(str(event.tenant.commission_rate))).quantize(Decimal("0.01"))

        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            tenant_id=event.tenant_id,
            total_amount=total_amount,
            commission_amount=commission,
            tenant_payout_amount=total_amount - commission,
            payment_status=PaymentStatus.PENDING,
        )
        db.add(booking)
        db.flush()  # populate booking.id before attaching line items

        for tier, quantity in line_items:
            db.add(BookingItem(booking_id=booking.id, tier_id=tier.id, quantity=quantity, unit_price=tier.price))

    db.refresh(booking)
    return booking
