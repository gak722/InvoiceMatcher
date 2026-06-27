"""Schemas for PDF upload and listing."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class PDFUploadItem(BaseModel):
    id: UUID
    file_name: str
    page_count: int | None
    file_path: str
    created_at: datetime


class PDFUploadFailed(BaseModel):
    file_name: str
    reason: str


class PDFUploadResponse(BaseModel):
    uploaded: list[PDFUploadItem]
    failed: list[PDFUploadFailed]


class PDFListItem(BaseModel):
    id: UUID
    file_name: str
    page_count: int | None
    size_bytes: int | None
    created_at: datetime


class PDFListResponse(BaseModel):
    items: list[PDFListItem]
