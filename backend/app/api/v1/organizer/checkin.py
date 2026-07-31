"""Gate check-in scanning. Open to BOTH staff roles (tenant_admin and
scan_agent) via `get_organizer_context` — but the tenant boundary is
still fully enforced: a ticket is only found if its booking's tenant_id
matches the caller's verified tenant, regardless of staff_role."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import OrganizerContext, get_organizer_context
from app.database import get_db
from app.models.booking import Booking
from app.models.ticket import Ticket
from app.schemas.checkin import CheckInRequest, CheckInResponse

router = APIRouter(prefix="/organizer/{tenant_id}/checkin", tags=["organizer"])


@router.post("", response_model=CheckInResponse)
def check_in_ticket(
    payload: CheckInRequest,
    ctx: OrganizerContext = Depends(get_organizer_context),
    db: Session = Depends(get_db),
):
    ticket = db.execute(
        select(Ticket)
        .join(Booking, Ticket.booking_id == Booking.id)
        .where(Ticket.qr_hash == payload.qr_hash, Booking.tenant_id == ctx.tenant_id)
        .with_for_update()
    ).scalar_one_or_none()

    if ticket is None:
        # Identical error whether the QR is bogus or belongs to a
        # different tenant's event — never confirm cross-tenant existence.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if ticket.is_checked_in:
        return CheckInResponse(ticket_id=str(ticket.id), already_checked_in=True, checked_in_at=ticket.checked_in_at)

    ticket.is_checked_in = True
    ticket.checked_in_at = datetime.now(timezone.utc)
    db.commit()

    return CheckInResponse(ticket_id=str(ticket.id), already_checked_in=False, checked_in_at=ticket.checked_in_at)
