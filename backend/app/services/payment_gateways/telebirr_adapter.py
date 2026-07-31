"""Telebirr webhook verification: `X-Telebirr-Signature` header, HMAC-
SHA256 hex digest of the raw body. Telebirr's numeric status codes are
mapped explicitly rather than trusted as booleans."""
import hashlib
import hmac
import json

from app.config import get_settings
from app.schemas.booking import PaymentWebhookPayload
from app.services.payment_gateways.base import InvalidWebhookSignature, PaymentGatewayAdapter

settings = get_settings()

_SUCCESS_CODE = "0"


class TelebirrAdapter(PaymentGatewayAdapter):
    name = "telebirr"

    def verify_and_parse(self, raw_body: bytes, headers: dict[str, str]) -> PaymentWebhookPayload:
        signature = headers.get("x-telebirr-signature")
        if not signature:
            raise InvalidWebhookSignature("Missing X-Telebirr-Signature header")

        expected = hmac.new(settings.payment_webhook_signing_secret.encode(), raw_body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise InvalidWebhookSignature("Signature mismatch")

        event = json.loads(raw_body)
        status = "success" if str(event.get("bizContent", {}).get("respCode")) == _SUCCESS_CODE else "failed"

        return PaymentWebhookPayload(
            transaction_ref=event.get("bizContent", {}).get("outTradeNo", ""),
            booking_id=event.get("bizContent", {}).get("merchOrderId"),
            status=status,
            amount=float(event.get("bizContent", {}).get("totalAmount", 0) or 0),
            gateway=self.name,
        )
