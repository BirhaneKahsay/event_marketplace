"""Chapa webhook verification: `Chapa-Signature` header, HMAC-SHA256 hex
digest of the raw request body using the shared webhook secret."""
import hashlib
import hmac
import json

from app.config import get_settings
from app.schemas.booking import PaymentWebhookPayload
from app.services.payment_gateways.base import InvalidWebhookSignature, PaymentGatewayAdapter

settings = get_settings()


class ChapaAdapter(PaymentGatewayAdapter):
    name = "chapa"

    def verify_and_parse(self, raw_body: bytes, headers: dict[str, str]) -> PaymentWebhookPayload:
        signature = headers.get("chapa-signature")
        if not signature:
            raise InvalidWebhookSignature("Missing Chapa-Signature header")

        expected = hmac.new(settings.payment_webhook_signing_secret.encode(), raw_body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise InvalidWebhookSignature("Signature mismatch")

        event = json.loads(raw_body)
        status_map = {"success": "success", "failed": "failed"}

        return PaymentWebhookPayload(
            transaction_ref=event.get("tx_ref", ""),
            booking_id=event.get("meta", {}).get("booking_id"),
            status=status_map.get(event.get("status", ""), "failed"),
            amount=float(event.get("amount", 0) or 0),
            gateway=self.name,
        )
