"""Schemas for reconciliation analysis."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class AnalysisSummary(BaseModel):
    order_count: int
    pdf_page_count: int
    matched_count: int
    missing_count: int
    extra_count: int
    unparsed_pages: int


class AnalysisResponse(BaseModel):
    request_id: UUID
    status: str
    summary: AnalysisSummary
    duration_ms: int


class MissingResultItem(BaseModel):
    order_id: str
    created_at: datetime


class ExtraResultItem(BaseModel):
    order_id: str
    pdf_file_name: str
    page_number: int
    pdf_page_id: UUID
    created_at: datetime


class ResultsResponse(BaseModel):
    type: str
    items: list[MissingResultItem] | list[ExtraResultItem]
    total: int
    page: int
    page_size: int
