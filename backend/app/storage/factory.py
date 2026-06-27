"""Storage backend factory — selects implementation from STORAGE_BACKEND env."""

from app.core.config import settings
from app.storage.base import StorageBackend
from app.storage.local import LocalStorage
from app.storage.s3_stub import S3Storage


def get_storage_backend() -> StorageBackend:
    """Return the configured storage backend instance."""
    match settings.storage_backend:
        case "local":
            return LocalStorage()
        case "s3":
            return S3Storage()
        case _:
            raise ValueError(f"Unknown STORAGE_BACKEND: {settings.storage_backend!r}. Expected 'local' or 's3'.")
