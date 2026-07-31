"""Public marketplace catalog — aggregates PUBLISHED events across every
tenant. No auth required. Never filters by tenant_id; that would defeat
the point of a shared marketplace."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.event import Event, EventStatus
from app.schemas.event import EventPublic, EventSearchParams

router = APIRouter(prefix="/marketplace/events", tags=["marketplace"])


@router.get("", response_model=list[EventPublic])
def browse_events(params: EventSearchParams = Depends(), db: Session = Depends(get_db)):
    stmt = (
        select(Event)
        .options(joinedload(Event.tenant), joinedload(Event.ticket_tiers))
        .where(Event.status == EventStatus.PUBLISHED)
    )

    if params.q:
        stmt = stmt.where(Event.title.ilike(f"%{params.q}%"))
    if params.category:
        stmt = stmt.where(Event.category == params.category)
    if params.venue:
        stmt = stmt.where(Event.venue.ilike(f"%{params.venue}%"))
    if params.date_from:
        stmt = stmt.where(Event.date >= params.date_from)
    if params.date_to:
        stmt = stmt.where(Event.date <= params.date_to)

    stmt = stmt.order_by(Event.date.asc()).offset((params.page - 1) * params.page_size).limit(params.page_size)

    events = db.execute(stmt).unique().scalars().all()
    return events


@router.get("/{event_id}", response_model=EventPublic)
def get_event(event_id: uuid.UUID, db: Session = Depends(get_db)):
    event = db.execute(
        select(Event)
        .options(joinedload(Event.tenant), joinedload(Event.ticket_tiers))
        .where(Event.id == event_id, Event.status == EventStatus.PUBLISHED)
    ).unique().scalar_one_or_none()

    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event
