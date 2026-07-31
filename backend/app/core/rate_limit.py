"""Redis-backed fixed-window rate limiter for sensitive endpoints (login,
register, password reset). Independent of the Nginx-layer rate limits —
this one keys on the *credential being attacked* (email) as well as IP,
so an attacker spraying one email from many IPs, or many emails from one
IP, is caught either way."""
from fastapi import HTTPException, Request, status

from app.core.redis_client import get_redis


class RateLimiter:
    def __init__(self, *, key_prefix: str, max_attempts: int, window_seconds: int):
        self.key_prefix = key_prefix
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds

    def _check(self, identifier: str) -> None:
        client = get_redis()
        key = f"ratelimit:{self.key_prefix}:{identifier}"
        current = client.incr(key)
        if current == 1:
            client.expire(key, self.window_seconds)
        if current > self.max_attempts:
            ttl = client.ttl(key)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many attempts. Try again in {max(ttl, 1)} seconds.",
                headers={"Retry-After": str(max(ttl, 1))},
            )

    def check_request(self, request: Request, *, extra_key: str | None = None) -> None:
        client_ip = request.client.host if request.client else "unknown"
        self._check(f"ip:{client_ip}")
        if extra_key:
            self._check(f"key:{extra_key.lower()}")

    def reset(self, extra_key: str) -> None:
        """Call on successful login to clear the failure counter for that
        identity, so legitimate users aren't penalized by earlier typos."""
        get_redis().delete(f"ratelimit:{self.key_prefix}:key:{extra_key.lower()}")


login_rate_limiter = RateLimiter(key_prefix="login", max_attempts=5, window_seconds=900)
register_rate_limiter = RateLimiter(key_prefix="register", max_attempts=5, window_seconds=3600)
refresh_rate_limiter = RateLimiter(key_prefix="refresh", max_attempts=20, window_seconds=900)
