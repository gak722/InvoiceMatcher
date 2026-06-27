"""Schemas for order file upload."""

from uuid import UUID

from pydantic import BaseModel


class OrderUploadResponse(BaseModel):
    request_id: UUID
    order_file_name: str
    row_count: int
    columns: list[str]


class OrderPreviewResponse(BaseModel):
    columns: list[str]
    rows: list[dict]
    total_rows: int
    preview_limit: int = 100
