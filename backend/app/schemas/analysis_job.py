"""Schemas for analysis job status."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ProgressInfo(BaseModel):
    phase: str | None = None
    current: int = 0
    total: int = 0
    percent: int = 0


class AnalysisStatusResponse(BaseModel):
    request_id: UUID
    job_id: UUID
    status: str  # queued, parsing, reconciling, completed, failed
    progress: ProgressInfo
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class AnalyzeEnqueueResponse(BaseModel):
    message: str = "Analysis started"
    job_id: UUID
    request_id: UUID
