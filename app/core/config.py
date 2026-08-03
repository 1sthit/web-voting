"""
Application configuration.
Loads settings from environment variables (.env).
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Web Voting Championship"
    APP_VERSION: str = "1.0.0"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True

    # postgresql+asyncpg://... untuk production.
    # sqlite+aiosqlite:///./web_voting.db untuk dev/test tanpa Postgres.
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/web_voting"
    SECRET_KEY: str = "change-this-secret-key"

    MIDTRANS_SERVER_KEY: str = ""
    MIDTRANS_CLIENT_KEY: str = ""
    MIDTRANS_IS_PRODUCTION: bool = False
    # URL publik webhook (ngrok/tunnel saat dev) — opsional, dipakai untuk
    # membangun URL callback yang dikirim ke Midtrans.
    APP_BASE_URL: str = "http://localhost:8000"

    REDIS_URL: str = "redis://localhost:6379/0"

    CLOUDFLARE_API_KEY: str = ""

    MAX_ACTIVE_USER: int = 500

    # CSRF protection for forms
    CSRF_COOKIE_NAME: str = "wvc_csrf_token"
    CSRF_SECRET_KEY: str = "change-this-super-secret-key"

    # Session cookie
    SESSION_COOKIE_NAME: str = "wvc_session"
    SESSION_MAX_AGE: int = 60 * 60 * 12  # 12 jam

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def is_redis_available(self) -> bool:
        return bool(self.REDIS_URL) and not self.REDIS_URL.startswith("memory://")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
