"""Abstract storage interface and path helpers.

All file operations in business code go through this interface,
never directly using fs/boto3.
"""

from abc import ABC, abstractmethod
from io import BytesIO


class StorageBackend(ABC):
    """Interface for file storage operations."""

    @abstractmethod
    async def put(self, key: str, data: bytes, content_type: str | None = None) -> None:
        """Store a file at the given key."""
        ...

    @abstractmethod
    async def get(self, key: str) -> BytesIO:
        """Retrieve a file as a byte stream."""
        ...

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Remove a file by key."""
        ...

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Return True if a file exists at key."""
        ...

    @abstractmethod
    async def list(self, prefix: str) -> list[str]:
        """Return all keys under the given prefix."""
        ...


# ── Path helpers ────────────────────────────────────────────────


def order_file_key(request_id: str, filename: str) -> str:
    """Storage key for an order file."""
    return f"requests/{request_id}/orders/{filename}"


def pdf_file_key(request_id: str, filename: str) -> str:
    """Storage key for an invoice PDF."""
    return f"requests/{request_id}/pdfs/{filename}"


def extra_page_key(request_id: str, order_id: str) -> str:
    """Storage key for an extracted extra PDF page."""
    return f"requests/{request_id}/extra_pages/error_{order_id}.pdf"
