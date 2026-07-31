"""Stripe adapter.

Stripe's `Stripe-Signature` header has the form
`t=<unix_timestamp>,v1=<hex_hmac>`. The signed payload is
`"{timestamp}.{raw_body}"` HMAC-SHA256'd with the webhook signing secret.
We also reject stale timestamps to blunt replay of an intercepted (but
validly-signed) request — Stripe's own libraries do the same.
"""
import hashlib
import hmac
import json
import time

from app.config import get_settings
from app.schemas.booking import PaymentWebhookPayload
from app.services.gateway_adapters.base import GatewayAdapter

settings = get_settings()


class StripeAdapter(GatewayAdapter):
    name = "stripe"

    def verify(self, raw_body: bytes, headers: dict[str, str]) -> None:
        header = headers.get("stripe-signature")
        if not header:
            raise ValueError("Missing Stripe-Signature header")

        parts = dict(item.split("=", 1) for item in header.split(",") if "=" in item)
        timestamp = parts.get("t")
        signature = parts.get("v1")
        if not timestamp or not signature:
            raise ValueError("Malformed Stripe-Signature header")

        if abs(time.time() - int(timestamp)) > settings.webhook_max_clock_skew_seconds:
            raise ValueError("Stripe webhook timestamp outside allowed skew")

        signed_payload = f"{timestamp}.".encode() + raw_body
        expected = hmac.new(settings.stripe_webhook_secret.encode(), signed_payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise ValueError("Invalid Stripe signature")

    def parse(self, raw_body: bytes) -> PaymentWebhookPayload:
        event = json.loads(raw_body)
        obj = event["data"]["object"]
        status = "success" if obj.get("payment_status") == "paid" else "failed"
        return PaymentWebhookPayload(
            transaction_ref=str(obj["id"]),
            booking_id=obj["metadata"]["booking_id"],
            status=status,
            amount=float(obj.get("amount_total", 0)) / 100,
            gateway=self.name,
        )
