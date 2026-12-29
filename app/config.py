from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DPDP Shield"
    environment: str = "development"
    redact_with: str = "[REDACTED]"
    confidence_threshold: float = 0.85
    database_url: str = "sqlite:///./dpdp_shield.db"

    model_config = SettingsConfigDict(env_prefix="DPDP_", env_file=".env")


@lru_cache
def get_settings() -> Settings:
    return Settings()
