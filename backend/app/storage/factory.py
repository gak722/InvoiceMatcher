"""Storage backend factory — always returns LocalStorage."""

from app.storage.base import StorageBackend
from app.storage.local import LocalStorage

_local_storage: LocalStorage | None = None


def get_storage_backend() -> StorageBackend:
    """Return the singleton LocalStorage instance."""
    global _local_storage
    if _local_storage is None:
        _local_storage = LocalStorage()
    return _local_storage
