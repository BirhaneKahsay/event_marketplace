"""Redis connection pool and a distributed lock helper scoped per ticket
tier. Used as the first line of defense in Pipeline A, backstopped by a
`SELECT ... FOR UPDATE` row lock inside the same DB transaction so
correctness never depends on Redis alone."""
from contextlib import contextmanager

import redis

from app.config import get_settings

settings = get_settings()

redis_pool = redis.ConnectionPool.from_url(settings.REDIS_URL, decode_responses=True)


def get_redis() -> redis.Redis:
    return redis.Redis(connection_pool=redis_pool)


class TierLockBusy(Exception):
    """Raised when a per-tier lock can't be acquired within the timeout —
    signals high contention, not unavailability."""


@contextmanager
def tier_inventory_lock(tier_id: str, *, timeout_seconds: float = 5.0, ttl_ms: int = 8000):
    """Short-lived distributed lock keyed by ticket_tier.id only — never by
    tenant or event — so a hot-selling event on Tenant X never contends
    with, or blocks, purchases for Tenant Y's events.
    """
    client = get_redis()
    lock = client.lock(
        name=f"lock:tier:{tier_id}",
        timeout=ttl_ms / 1000,
        blocking_timeout=timeout_seconds,
    )
    acquired = lock.acquire(blocking=True)
    if not acquired:
        raise TierLockBusy(f"Could not acquire lock for tier {tier_id}")
    try:
        yield
    finally:
        try:
            lock.release()
        except Exception:  # noqa: BLE001 - lock may have already expired
            pass
