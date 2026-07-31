"""Each payment gateway has its own signature scheme and payload shape.
An adapter's job is exactly two things: (1) verify authenticity of the
raw request using that gateway's own scheme, and (2) translate the
gateway-native payload into our normalized `PaymentWebhookPayload`. The
webhook route never branches on gateway-specific logic itself — it just
picks an adapter and calls these two methods.
"""
from abc import ABC, abstractmethod

from app.schemas.booking import PaymentWebhookPayload


class GatewayAdapter(ABC):
    name: str

    @abstractmethod
    def verify(self, raw_body: bytes, headers: dict[str, str]) -> None:
        """Raises ValueError if the request cannot be authenticated."""

    @abstractmethod
    def parse(self, raw_body: bytes) -> PaymentWebhookPayload:
        """Maps the gateway's native JSON shape to our normalized schema."""
