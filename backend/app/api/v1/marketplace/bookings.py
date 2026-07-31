"""Checkout entry point for shoppers. Requires a logged-in global user;
delegates the actual concurrency-safe, multi-tier inventory hold to
Pipeline A."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.booking import ReservationRequest, ReservationResponse
from app.services.reservation_service import reserve_tickets

router = APIRouter(prefix="/marketplace/bookings", tags=["marketplace"])
settings = get_settings()


@router.post("", response_model=ReservationResponse, status_code=201)
def create_reservation(
    payload: ReservationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = reserve_tickets(
        db,
        user_id=user.id,
        event_id=payload.event_id,
        items=payload.items,
    )
    return ReservationResponse(
        booking_id=booking.id,
        total_amount=float(booking.total_amount),
        payment_status=booking.payment_status,
        hold_expires_in_seconds=settings.reservation_hold_seconds,
    )
