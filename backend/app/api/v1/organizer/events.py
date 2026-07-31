"""Tenant dashboard: event management. Mounted at
/api/v1/organizer/{tenant_id}/events — but `tenant_id` is NEVER trusted
from the path for filtering; `OrganizerContext.tenant_id` (re-derived
server-side from tenant_staff) is the only value ever used in a WHERE
clause. This is the pattern every organizer-scoped query in this codebase
must follow.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import OrganizerContext, get_organizer_context, require_tenant_admin
from app.database import get_db
from app.models.event import Event, EventStatus
from app.schemas.event import EventPublic
from app.schemas.organizer import EventCreate, EventUpdate

router = APIRouter(prefix="/organizer/{tenant_id}/events", tags=["organizer"])


@router.get("", response_model=list[EventPublic])
def list_tenant_events(
    ctx: OrganizerContext = Depends(get_organizer_context),
    db: Session = Depends(get_db),
):
    # tenant_id always comes from ctx, never from the {tenant_id} path
    # segment — the path value was only used to *establish* ctx.
    stmt = select(Event).where(Event.tenant_id == ctx.tenant_id).order_by(Event.date.desc())
    return db.execute(stmt).scalars().all()


@router.post("", response_model=EventPublic, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    ctx: OrganizerContext = Depends(require_tenant_admin),
    db: Session = Depends(get_db),
):
    event = Event(tenant_id=ctx.tenant_id, status=EventStatus.DRAFT, **payload.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def _get_owned_event_or_404(db: Session, ctx: OrganizerContext, event_id: uuid.UUID) -> Event:
    """Single shared helper — every mutation route funnels through this so
    the tenant_id check can never be forgotten on a new endpoint."""
    event = db.execute(
        select(Event).where(Event.id == event_id, Event.tenant_id == ctx.tenant_id)
    ).scalar_one_or_none()
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event


@router.patch("/{event_id}", response_model=EventPublic)
def update_event(
    event_id: uuid.UUID,
    payload: EventUpdate,
    ctx: OrganizerContext = Depends(require_tenant_admin),
    db: Session = Depends(get_db),
):
    event = _get_owned_event_or_404(db, ctx, event_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(event, field, value)
    db.commit()
    db.refresh(event)
    return event


@router.post("/{event_id}/publish", response_model=EventPublic)
def publish_event(
    event_id: uuid.UUID,
    ctx: OrganizerContext = Depends(require_tenant_admin),
    db: Session = Depends(get_db),
):
    event = _get_owned_event_or_404(db, ctx, event_id)
    event.status = EventStatus.PUBLISHED
    db.commit()
    db.refresh(event)
    return event
