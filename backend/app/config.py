"""Centralized application settings, loaded from environment variables."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "production"

    DATABASE_URL:str
    REDIS_URL:str
    JWT_SECRET_KEY:str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14

    # How long a shopper's inventory hold is valid before the lock releases.
    reservation_hold_seconds: int = 600

    default_commission_rate: float = 0.05

    # --- Auth hardening ---
    max_failed_login_attempts: int = 5
    account_lockout_minutes: int = 15
    login_rate_limit_per_minute: int = 10
    register_rate_limit_per_hour: int = 5
    min_password_length: int = 12

    # --- Payment gateway signing secrets (one per gateway, never shared) ---
    chapa_webhook_secret: str = "CHANGE_ME_IN_PRODUCTION"
    stripe_webhook_secret: str = "CHANGE_ME_IN_PRODUCTION"
    telebirr_webhook_secret: str = "CHANGE_ME_IN_PRODUCTION"
    # Reject webhook payloads with a timestamp older than this, to blunt
    # replay of a captured (but validly-signed) request.
    webhook_max_clock_skew_seconds: int = 300


@lru_cache
def get_settings() -> Settings:
    return Settings()
