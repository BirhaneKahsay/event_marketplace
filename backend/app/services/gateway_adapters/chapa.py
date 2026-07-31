"""Chapa (Ethiopian payment gateway) adapter.

Chapa signs webhook callbacks with an HMAC-SHA256 of the raw request body
using the merchant's webhook secret, delivered in the `Chapa-Signature`
header. We additionally require our own `tx_ref` (set to the booking id
at payment-initiation time) to be present so a payload can't reference an
arbitrary booking.
"""
import hashlib
import hmac
import json

from app.config import get_settings
from app.schemas.booking import PaymentWebhookPayload
from app.services.gateway_adapters.base import GatewayAdapter

settings = get_settings()


class ChapaAdapter(GatewayAdapter):
    name = "chapa"

    def verify(self, raw_body: bytes, headers: dict[str, str]) -> None:
        signature = headers.get("chapa-signature")
        if not signature:
            raise ValueError("Missing Chapa-Signature header")
        expected = hmac.new(settings.chapa_webhook_secret.encode(), raw_body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise ValueError("Invalid Chapa signature")

    def parse(self, raw_body: bytes) -> PaymentWebhookPayload:
        data = json.loads(raw_body)
        status = "success" if data.get("status") == "success" else "failed"
        return PaymentWebhookPayload(
            transaction_ref=str(data["reference"]),
            booking_id=data["tx_ref"],
            status=status,
            amount=float(data.get("amount", 0)),
            gateway=self.name,
        )
