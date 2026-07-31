from fastapi import APIRouter

from app.api.v1.auth import router as auth
from app.api.v1.marketplace import bookings as marketplace_bookings
from app.api.v1.marketplace import events as marketplace_events
from app.api.v1.organizer import checkin as organizer_checkin
from app.api.v1.organizer import dashboard as organizer_dashboard
from app.api.v1.organizer import events as organizer_events
from app.api.v1.webhooks import payments as payment_webhooks

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(marketplace_events.router)
api_router.include_router(marketplace_bookings.router)
api_router.include_router(organizer_events.router)
api_router.include_router(organizer_dashboard.router)
api_router.include_router(organizer_checkin.router)
api_router.include_router(payment_webhooks.router)
