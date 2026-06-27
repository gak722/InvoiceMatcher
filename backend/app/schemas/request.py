"""Schemas for request lifecycle."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class RequestCreate(BaseModel):
    name: str | None = Field(None, description="Optional user-friendly label")


class RequestResponse(BaseModel):
    id: UUID
    name: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class RequestResultSummary(BaseModel):
    missing_count: int
    extra_count: int


class RequestListItem(BaseModel):
    id: UUID
    name: str | None
    status: str
    order_file_name: str | None
    pdf_count: int
    has_results: bool
    created_at: datetime
    updated_at: datetime


class RequestListResponse(BaseModel):
    items: list[RequestListItem]
    total: int
    page: int
    page_size: int


class PDFItem(BaseModel):
    id: UUID
    file_name: str
    page_count: int | None
    created_at: datetime


class RequestDetailResponse(BaseModel):
    id: UUID
    name: str | None
    status: str
    order_file_name: str | None
    order_file_path: str | None
    error_message: str | None
    pdfs: list[PDFItem]
    has_results: bool
    result_summary: RequestResultSummary | None
    created_at: datetime
    updated_at: datetime
