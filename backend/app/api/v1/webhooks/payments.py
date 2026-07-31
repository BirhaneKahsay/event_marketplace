"""Asynchronous payment gateway callback (Chapa / Stripe / Telebirr).

Each gateway has its own signature scheme (see app/services/payment_gateways/*),
verified BEFORE any payload parsing or DB access. After verification,
idempotent settlement is delegated to `process_payment_webhook`, keyed off
the unique `gateway_transaction_ref`.
"""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.payment_gateways.base import InvalidWebhookSignature
from app.services.payment_gateways.registry import get_adapter
from app.services.payment_service import process_payment_webhook

router = APIRouter(prefix="/webhooks/payments", tags=["webhooks"])


@router.post("/{gateway}", status_code=status.HTTP_200_OK)
async def payment_webhook(gateway: str, request: Request, db: Session = Depends(get_db)):
    adapter = get_adapter(gateway)
    if adapter is None:
        # Deliberately vague — don't confirm/deny which gateway names are
        # configured to an unauthenticated caller.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    raw_body = await request.body()
    headers = {k.lower(): v for k, v in request.headers.items()}

    try:
        payload = adapter.verify_and_parse(raw_body, headers)
    except InvalidWebhookSignature as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Malformed webhook payload") from exc

    try:
        booking = process_payment_webhook(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return {"booking_id": str(booking.id), "payment_status": booking.payment_status.value}
