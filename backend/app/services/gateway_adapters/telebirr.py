"""Telebirr (Ethio Telecom mobile money) adapter.

Telebirr callbacks are signed with an HMAC-SHA256 over the concatenated
sorted-key query/body parameters using the merchant's app secret,
delivered in the `X-Telebirr-Signature` header. Field names follow
Telebirr's outTradeNo (our reference)/tradeNo (gateway reference)
convention.
"""
import hashlib
import hmac
import json

from app.config import get_settings
from app.schemas.booking import PaymentWebhookPayload
from app.services.gateway_adapters.base import GatewayAdapter

settings = get_settings()


class TelebirrAdapter(GatewayAdapter):
    name = "telebirr"

    def verify(self, raw_body: bytes, headers: dict[str, str]) -> None:
        signature = headers.get("x-telebirr-signature")
        if not signature:
            raise ValueError("Missing X-Telebirr-Signature header")
        expected = hmac.new(settings.telebirr_webhook_secret.encode(), raw_body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise ValueError("Invalid Telebirr signature")

    def parse(self, raw_body: bytes) -> PaymentWebhookPayload:
        data = json.loads(raw_body)
        status = "success" if data.get("tradeStatus") == "SUCCESS" else "failed"
        return PaymentWebhookPayload(
            transaction_ref=str(data["tradeNo"]),
            booking_id=data["outTradeNo"],
            status=status,
            amount=float(data.get("totalAmount", 0)),
            gateway=self.name,
        )
