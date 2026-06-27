"""Request lifecycle CRUD API."""

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_admin_user, get_analyst_or_admin, get_current_user
from app.db.session import get_db
from app.models import (
    PDFFile,
    ReconciliationResult,
    Request,
    User,
)
from app.schemas.request import (
    PDFItem,
    RequestCreate,
    RequestDetailResponse,
    RequestListItem,
    RequestListResponse,
    RequestResponse,
    RequestResultSummary,
)
from app.storage import get_storage_backend

logger = logging.getLogger("api")
router = APIRouter(prefix="/api/requests", tags=["requests"])


@router.post("", response_model=RequestResponse, status_code=201)
async def create_request(
    body: RequestCreate,
    current_user: User = Depends(get_analyst_or_admin),
    db: AsyncSession = Depends(get_db),
) -> RequestResponse:
    """Create a new reconciliation request."""
    req = Request(
        id=uuid.uuid4(),
        name=body.name,
        status="uploaded",
        created_by=current_user.id,
    )
    db.add(req)
    await db.flush()
    await db.refresh(req)

    logger.info(
        "request.created",
        extra={"request_id": str(req.id), "event": "request.created"},
    )
    return RequestResponse(
        id=req.id,
        name=req.name,
        status=req.status,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


@router.get("", response_model=RequestListResponse)
async def list_requests(
    current_user: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> RequestListResponse:
    """List all requests, sorted by created_at descending."""
    # Count total
    total_q = select(func.count(Request.id))
    total_result = await db.execute(total_q)
    total = total_result.scalar_one()

    # Fetch page
    offset = (page - 1) * page_size
    stmt = select(Request).order_by(Request.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(stmt)
    requests = result.scalars().all()

    items: list[RequestListItem] = []
    for req in requests:
        # Count PDFs
        pdf_count_q = select(func.count(PDFFile.id)).where(PDFFile.request_id == req.id)
        pdf_count_result = await db.execute(pdf_count_q)
        pdf_count = pdf_count_result.scalar_one()

        # Check if results exist
        results_q = select(func.count(ReconciliationResult.id)).where(ReconciliationResult.request_id == req.id)
        results_result = await db.execute(results_q)
        has_results = results_result.scalar_one() > 0

        items.append(
            RequestListItem(
                id=req.id,
                name=req.name,
                status=req.status,
                order_file_name=req.order_file_name,
                pdf_count=pdf_count,
                has_results=has_results,
                created_at=req.created_at,
                updated_at=req.updated_at,
            )
        )

    return RequestListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{request_id}", response_model=RequestDetailResponse)
async def get_request(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RequestDetailResponse:
    """Get full request detail including PDF list and result summary."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    # Fetch PDFs
    pdf_stmt = select(PDFFile).where(PDFFile.request_id == request_id).order_by(PDFFile.created_at)
    pdf_result = await db.execute(pdf_stmt)
    pdfs = pdf_result.scalars().all()

    # Check results
    results_q = select(func.count(ReconciliationResult.id)).where(ReconciliationResult.request_id == request_id)
    results_result = await db.execute(results_q)
    has_results = results_result.scalar_one() > 0

    result_summary = None
    if has_results:
        missing_q = select(func.count(ReconciliationResult.id)).where(
            ReconciliationResult.request_id == request_id,
            ReconciliationResult.mismatch_type == "missing_in_pdf",
        )
        extra_q = select(func.count(ReconciliationResult.id)).where(
            ReconciliationResult.request_id == request_id,
            ReconciliationResult.mismatch_type == "extra_in_pdf",
        )
        missing_count = (await db.execute(missing_q)).scalar_one()
        extra_count = (await db.execute(extra_q)).scalar_one()
        result_summary = RequestResultSummary(missing_count=missing_count, extra_count=extra_count)

    return RequestDetailResponse(
        id=req.id,
        name=req.name,
        status=req.status,
        order_file_name=req.order_file_name,
        order_file_path=req.order_file_path,
        error_message=req.error_message,
        pdfs=[PDFItem(id=p.id, file_name=p.file_name, page_count=p.page_count, created_at=p.created_at) for p in pdfs],
        has_results=has_results,
        result_summary=result_summary,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


@router.delete("/{request_id}", status_code=204)
async def delete_request(
    request_id: uuid.UUID,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a request and all associated data (DB cascade + storage files). Admin only."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    # Delete storage files under request prefix
    storage = get_storage_backend()
    prefix = f"requests/{request_id}/"
    try:
        keys = await storage.list(prefix)
        for key in keys:
            await storage.delete(key)
    except Exception:
        logger.warning("Storage cleanup error", extra={"request_id": str(request_id)})

    # DB cascade will handle child rows
    await db.delete(req)
    await db.commit()

    logger.info(
        "request.deleted",
        extra={"request_id": str(request_id), "event": "request.deleted"},
    )
