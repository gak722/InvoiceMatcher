"""Analysis (reconciliation) endpoints — enqueue background jobs and fetch results."""

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_analyst_or_admin, get_current_user
from app.db.session import get_db
from app.models import PDFFile, PDFPage, ReconciliationResult, Request, User
from app.schemas.analysis import (
    ExtraResultItem,
    MissingResultItem,
    ResultsResponse,
)
from app.schemas.analysis_job import AnalyzeEnqueueResponse
from app.services.worker import enqueue_analysis

logger = logging.getLogger("api")
router = APIRouter(tags=["analysis"])


@router.post("/api/requests/{request_id}/analyze", status_code=status.HTTP_202_ACCEPTED)
async def analyze_request(
    request_id: uuid.UUID,
    current_user: User = Depends(get_analyst_or_admin),
    db: AsyncSession = Depends(get_db),
) -> AnalyzeEnqueueResponse:
    """Enqueue background analysis for a request. Returns immediately with a job_id."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    # Preconditions
    from app.models import OrderRow

    order_exists_q = select(func.count(OrderRow.id)).where(OrderRow.request_id == request_id)
    order_count = (await db.execute(order_exists_q)).scalar_one()
    if order_count == 0:
        raise HTTPException(status_code=400, detail="MISSING_ORDER_FILE")

    pdf_exists_q = select(func.count(PDFFile.id)).where(PDFFile.request_id == request_id)
    pdf_count = (await db.execute(pdf_exists_q)).scalar_one()
    if pdf_count == 0:
        raise HTTPException(status_code=400, detail="MISSING_PDFS")

    # Enqueue background job
    try:
        job_id = await enqueue_analysis(request_id)
    except ValueError as e:
        if "ANALYSIS_IN_PROGRESS" in str(e):
            raise HTTPException(status_code=409, detail="ANALYSIS_IN_PROGRESS")
        raise HTTPException(status_code=400, detail=str(e))

    logger.info(
        "analysis.enqueued",
        extra={"event": "analysis.enqueued", "request_id": str(request_id), "job_id": str(job_id)},
    )

    return AnalyzeEnqueueResponse(
        message="Analysis started",
        job_id=job_id,
        request_id=request_id,
    )


@router.get("/api/requests/{request_id}/results")
async def get_results(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    type: str = Query(..., pattern="^(missing_in_pdf|extra_in_pdf)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> ResultsResponse:
    """Get paginated reconciliation results for a request."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    # Check if analysis has been run
    results_count_q = select(func.count(ReconciliationResult.id)).where(ReconciliationResult.request_id == request_id)
    if (await db.execute(results_count_q)).scalar_one() == 0:
        raise HTTPException(status_code=400, detail="NO_RESULTS")

    # Count total for type
    total_q = select(func.count(ReconciliationResult.id)).where(
        ReconciliationResult.request_id == request_id,
        ReconciliationResult.mismatch_type == type,
    )
    total = (await db.execute(total_q)).scalar_one()

    # Fetch page
    offset = (page - 1) * page_size
    stmt = (
        select(ReconciliationResult)
        .where(
            ReconciliationResult.request_id == request_id,
            ReconciliationResult.mismatch_type == type,
        )
        .order_by(ReconciliationResult.created_at)
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    items = result.scalars().all()

    if type == "missing_in_pdf":
        return ResultsResponse(
            type=type,
            items=[MissingResultItem(order_id=r.order_id, created_at=r.created_at) for r in items],
            total=total,
            page=page,
            page_size=page_size,
        )
    else:
        extra_items: list[ExtraResultItem] = []
        for r in items:
            page_info = await _get_page_info(r.pdf_page_id, db)
            extra_items.append(
                ExtraResultItem(
                    order_id=r.order_id,
                    pdf_file_name=page_info["file_name"] if page_info else "unknown",
                    page_number=page_info["page_number"] if page_info else 0,
                    pdf_page_id=r.pdf_page_id if r.pdf_page_id else uuid.uuid4(),
                    created_at=r.created_at,
                )
            )
        return ResultsResponse(
            type=type,
            items=extra_items,
            total=total,
            page=page,
            page_size=page_size,
        )


async def _get_page_info(pdf_page_id: uuid.UUID | None, db: AsyncSession) -> dict | None:
    """Get PDF file name and page number for a pdf_page_id."""
    if pdf_page_id is None:
        return None
    page = await db.get(PDFPage, pdf_page_id)
    if page is None:
        return None
    pdf_file = await db.get(PDFFile, page.pdf_file_id)
    return {
        "file_name": pdf_file.file_name if pdf_file else "unknown",
        "page_number": page.page_number,
    }
