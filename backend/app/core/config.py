"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings validated at startup."""

    app_env: str = "development"
    log_level: str = "INFO"
    max_upload_mb: int = 10
    max_batch_files: int = 20

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    llm_timeout_seconds: int = 30
    llm_max_retries: int = 3

    price_hike_threshold_pct: float = 2.0
    math_rounding_tolerance_inr: float = 1.0

    database_url: str = "postgresql+asyncpg://marginguard:marginguard@localhost:5432/marginguard"

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
