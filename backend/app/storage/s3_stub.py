"""S3 storage stub — raises NotImplementedError until Phase 2."""

from io import BytesIO

from app.storage.base import StorageBackend


class S3Storage(StorageBackend):
    """Placeholder S3 implementation.

    Full implementation planned for Phase 2. Use STORAGE_BACKEND=local for now.
    """

    async def put(self, key: str, data: bytes, content_type: str | None = None) -> None:
        raise NotImplementedError(
            "S3 storage is not yet implemented. Set STORAGE_BACKEND=local in .env to use local disk."
        )

    async def get(self, key: str) -> BytesIO:
        raise NotImplementedError(
            "S3 storage is not yet implemented. Set STORAGE_BACKEND=local in .env to use local disk."
        )

    async def delete(self, key: str) -> None:
        raise NotImplementedError(
            "S3 storage is not yet implemented. Set STORAGE_BACKEND=local in .env to use local disk."
        )

    async def exists(self, key: str) -> bool:
        raise NotImplementedError(
            "S3 storage is not yet implemented. Set STORAGE_BACKEND=local in .env to use local disk."
        )

    async def list(self, prefix: str) -> list[str]:
        raise NotImplementedError(
            "S3 storage is not yet implemented. Set STORAGE_BACKEND=local in .env to use local disk."
        )
