"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = "postgresql://invoicematcher:invoicematcher@localhost:5432/invoicematcher"

    # Storage
    storage_backend: str = "local"
    storage_local_path: str = "./data/storage"

    # API
    api_port: int = 8000
    api_host: str = "0.0.0.0"
    debug: bool = False

    # CORS — comma-separated origins, default allows local dev
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    # Phase 2 placeholders
    redis_url: str | None = None
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    aws_s3_bucket: str | None = None
    aws_region: str | None = None

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


settings = Settings()
