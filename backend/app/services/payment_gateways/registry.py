"""Maps the `{gateway}` URL segment to its adapter. Unknown gateway names
are rejected outright — never silently fall back to a default verifier."""
from app.services.payment_gateways.base import PaymentGatewayAdapter
from app.services.payment_gateways.chapa_adapter import ChapaAdapter
from app.services.payment_gateways.stripe_adapter import StripeAdapter
from app.services.payment_gateways.telebirr_adapter import TelebirrAdapter

_ADAPTERS: dict[str, PaymentGatewayAdapter] = {
    "stripe": StripeAdapter(),
    "chapa": ChapaAdapter(),
    "telebirr": TelebirrAdapter(),
}


def get_adapter(gateway: str) -> PaymentGatewayAdapter | None:
    return _ADAPTERS.get(gateway.lower())
