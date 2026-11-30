"""Application configuration loaded from environment variables / .env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Фокус"
    environment: str = "development"

    # PostgreSQL is the primary database. The SQLite default only exists for
    # the legacy import script and is never used by the API.
    database_url: str = (
        "postgresql+psycopg://focus:focus-local@127.0.0.1:5432/focus"
    )

    secret_key: str = "dev-only-secret-change-me-before-deploying"
    access_token_expire_minutes: int = 60 * 24

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_base_url: str = "http://localhost:5173"
    app_timezone: str = "Asia/Tomsk"

    # Exposes the password-reset link in the API response for local QA only.
    dev_mode: bool = False

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    smtp_use_tls: bool = True

    rate_limit_attempts: int = 10
    rate_limit_window_seconds: int = 300
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_from)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
