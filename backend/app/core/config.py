from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration, loaded from environment or backend/.env."""

    app_name: str = "CivicEye API"
    app_version: str = "0.1.0"

    # sqlite fallback keeps the prototype runnable without a PostGIS server.
    # production profile uses postgresql:// with PostGIS (see deployment/docker).
    database_url: str = "sqlite:///./civiceye-dev.db"

    jwt_secret: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # upload limits (SRS NFR-11)
    upload_dir: str = "../storage/complaint_images"
    max_image_bytes: int = 5 * 1024 * 1024
    allowed_image_types: dict[str, str] = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
    }

    cors_origins: list[str] = ["http://localhost:3000"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
