"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = "postgresql://invoicematcher:invoicematcher@localhost:5432/invoicematcher"

    # Storage — local disk only
    storage_local_path: str = "./data/storage"

    # API
    api_port: int = 8000
    api_host: str = "0.0.0.0"
    debug: bool = False

    # CORS — comma-separated origins, default allows local dev
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    # Auth
    jwt_secret: str = "change-me-in-production-use-a-real-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 hours

    # Background worker
    worker_max_retries: int = 3

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


settings = Settings()
