"""Common interface every gateway adapter implements. Verification MUST
happen before any parsing of untrusted fields — an adapter that parses
first and verifies second is a bug, not a style choice."""
from abc import ABC, abstractmethod

from app.schemas.booking import PaymentWebhookPayload


class InvalidWebhookSignature(Exception):
    pass


class PaymentGatewayAdapter(ABC):
    name: str

    @abstractmethod
    def verify_and_parse(self, raw_body: bytes, headers: dict[str, str]) -> PaymentWebhookPayload:
        """Verify the request's authenticity against this gateway's
        signature scheme, then map its native payload shape into the
        platform-normalized PaymentWebhookPayload. Raise
        InvalidWebhookSignature on any verification failure."""
        raise NotImplementedError
