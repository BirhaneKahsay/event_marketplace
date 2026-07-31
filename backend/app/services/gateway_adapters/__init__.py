from app.services.gateway_adapters.base import GatewayAdapter
from app.services.gateway_adapters.chapa import ChapaAdapter
from app.services.gateway_adapters.stripe import StripeAdapter
from app.services.gateway_adapters.telebirr import TelebirrAdapter

_ADAPTERS: dict[str, GatewayAdapter] = {
    "chapa": ChapaAdapter(),
    "stripe": StripeAdapter(),
    "telebirr": TelebirrAdapter(),
}


def get_adapter(gateway: str) -> GatewayAdapter:
    adapter = _ADAPTERS.get(gateway.lower())
    if adapter is None:
        raise ValueError(f"Unsupported payment gateway: {gateway}")
    return adapter
