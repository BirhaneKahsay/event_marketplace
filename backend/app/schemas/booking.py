import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.booking import PaymentStatus


class ReservationItem(BaseModel):
    tier_id: uuid.UUID
    quantity: int = Field(ge=1, le=10)


class ReservationRequest(BaseModel):
    event_id: uuid.UUID
    items: list[ReservationItem] = Field(min_length=1, max_length=10)

    @field_validator("items")
    @classmethod
    def no_duplicate_tiers(cls, items: list[ReservationItem]) -> list[ReservationItem]:
        tier_ids = [item.tier_id for item in items]
        if len(tier_ids) != len(set(tier_ids)):
            raise ValueError("Each ticket tier may only appear once per reservation request")
        total_quantity = sum(item.quantity for item in items)
        if total_quantity > 20:
            raise ValueError("A single booking may not exceed 20 tickets")
        return items


class ReservationResponse(BaseModel):
    booking_id: uuid.UUID
    total_amount: float
    payment_status: PaymentStatus
    hold_expires_in_seconds: int


class PaymentWebhookPayload(BaseModel):
    """Normalized shape produced by gateway-specific adapters (Chapa/
    Stripe/Telebirr) after signature verification. `transaction_ref` is
    the gateway's unique reference and doubles as our idempotency key."""

    model_config = ConfigDict(extra="ignore")

    transaction_ref: str
    booking_id: uuid.UUID
    status: str  # "success" | "failed"
    amount: float
    gateway: str
