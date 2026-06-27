"""Analysis status endpoint — poll for background job progress."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.db.session import get_db
from app.models import AnalysisJob, Request, User
from app.schemas.analysis_job import AnalysisStatusResponse, ProgressInfo

router = APIRouter(tags=["analysis"])


@router.get("/api/requests/{request_id}/analysis-status")
async def get_analysis_status(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisStatusResponse:
    """Get the current status and progress of an analysis job."""
    # Verify request exists
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    # Find the most recent job
    stmt = (
        select(AnalysisJob)
        .where(AnalysisJob.request_id == request_id)
        .order_by(AnalysisJob.created_at.desc())
        .limit(1)
    )
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()

    if job is None:
        raise HTTPException(status_code=404, detail="No analysis job found for this request")

    total = job.progress_total or 0
    current = job.progress_current or 0
    percent = int((current / total * 100)) if total > 0 else 0

    return AnalysisStatusResponse(
        request_id=request_id,
        job_id=job.id,
        status=job.status,
        progress=ProgressInfo(
            phase=job.progress_phase,
            current=current,
            total=total,
            percent=min(percent, 100),
        ),
        error_message=job.error_message,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )
