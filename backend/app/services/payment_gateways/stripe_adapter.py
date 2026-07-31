"""Stripe webhook verification, following Stripe's documented scheme:
header `Stripe-Signature: t=<timestamp>,v1=<hex_hmac>`, HMAC-SHA256 over
the string `f"{timestamp}.{raw_body}"`. A timestamp tolerance window
defends against replay of an old, legitimately-signed payload."""
import hashlib
import hmac
import json
import time

from app.config import get_settings
from app.schemas.booking import PaymentWebhookPayload
from app.services.payment_gateways.base import InvalidWebhookSignature, PaymentGatewayAdapter

settings = get_settings()
_TOLERANCE_SECONDS = 300


class StripeAdapter(PaymentGatewayAdapter):
    name = "stripe"

    def verify_and_parse(self, raw_body: bytes, headers: dict[str, str]) -> PaymentWebhookPayload:
        signature_header = headers.get("stripe-signature")
        if not signature_header:
            raise InvalidWebhookSignature("Missing Stripe-Signature header")

        parts = dict(item.split("=", 1) for item in signature_header.split(",") if "=" in item)
        timestamp, signature = parts.get("t"), parts.get("v1")
        if not timestamp or not signature:
            raise InvalidWebhookSignature("Malformed Stripe-Signature header")

        if abs(time.time() - int(timestamp)) > _TOLERANCE_SECONDS:
            raise InvalidWebhookSignature("Webhook timestamp outside tolerance window (possible replay)")

        signed_payload = f"{timestamp}.{raw_body.decode()}".encode()
        expected = hmac.new(settings.payment_webhook_signing_secret.encode(), signed_payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise InvalidWebhookSignature("Signature mismatch")

        event = json.loads(raw_body)
        data = event.get("data", {}).get("object", {})
        status_map = {"succeeded": "success", "payment_failed": "failed"}

        return PaymentWebhookPayload(
            transaction_ref=data.get("id", ""),
            booking_id=data.get("metadata", {}).get("booking_id"),
            status=status_map.get(event.get("type", "").split(".")[-1], "failed"),
            amount=(data.get("amount", 0) or 0) / 100,
            gateway=self.name,
        )
