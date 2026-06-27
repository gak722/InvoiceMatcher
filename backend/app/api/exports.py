"""Export endpoints — download missing CSV and extra pages ZIP."""

import csv
import io
import logging
import uuid
from datetime import UTC, datetime
from io import BytesIO
from zipfile import ZipFile

import pypdf
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.responses import StreamingResponse

from app.core.auth import get_current_user
from app.db.session import get_db
from app.models import PDFFile, PDFPage, ReconciliationResult, Request, User
from app.storage import extra_page_key, get_storage_backend

logger = logging.getLogger("api")
router = APIRouter(tags=["export"])

EXTRA_PAGE_GENERATED_FLAG = "extra_pages_generated"  # not used yet


@router.get("/api/requests/{request_id}/export/missing")
async def export_missing_csv(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Export missing order IDs as a CSV file."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    await _check_has_results(request_id, db)

    # Fetch missing results
    stmt = (
        select(ReconciliationResult)
        .where(
            ReconciliationResult.request_id == request_id,
            ReconciliationResult.mismatch_type == "missing_in_pdf",
        )
        .order_by(ReconciliationResult.order_id)
    )
    result = await db.execute(stmt)
    missing_rows = result.scalars().all()

    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["request_id", "request_name", "order_id", "exported_at"])
    now = datetime.now(UTC).isoformat()
    for row in missing_rows:
        writer.writerow([str(request_id), req.name or "", row.order_id, now])

    csv_bytes = output.getvalue().encode("utf-8-sig")

    return StreamingResponse(
        iter([csv_bytes]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="missing_{request_id}.csv"',
        },
    )


@router.get("/api/requests/{request_id}/export/extra")
async def export_extra_zip(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Export extra PDF pages as a ZIP file of single-page PDFs."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    await _check_has_results(request_id, db)

    # Fetch extra results with page info
    stmt = (
        select(ReconciliationResult)
        .where(
            ReconciliationResult.request_id == request_id,
            ReconciliationResult.mismatch_type == "extra_in_pdf",
        )
        .options(selectinload(ReconciliationResult.request))  # not needed
    )
    result = await db.execute(stmt)
    extra_rows = result.scalars().all()

    if not extra_rows:
        raise HTTPException(status_code=400, detail="No extra pages to export")

    storage = get_storage_backend()
    zip_buffer = BytesIO()

    with ZipFile(zip_buffer, "w") as zf:
        for row in extra_rows:
            # Look up the page to find source PDF
            if row.pdf_page_id is None:
                continue
            page = await db.get(PDFPage, row.pdf_page_id)
            if page is None:
                continue

            pdf_file = await db.get(PDFFile, page.pdf_file_id)
            if pdf_file is None:
                continue

            try:
                # Read source PDF from storage
                stream = await storage.get(pdf_file.file_path)
                pdf_bytes = stream.read()

                # Extract single page using pypdf
                reader = pypdf.PdfReader(BytesIO(pdf_bytes))
                if page.page_number >= len(reader.pages):
                    continue

                writer = pypdf.PdfWriter()
                writer.add_page(reader.pages[page.page_number])

                page_buffer = BytesIO()
                writer.write(page_buffer)
                page_buffer.seek(0)

                # Determine filename
                order_id = row.order_id
                if not order_id:
                    order_id = f"unknown_page_{row.pdf_page_id}"
                filename = f"error_{order_id}.pdf"

                # Also store for future reuse
                extra_key = extra_page_key(str(request_id), order_id)
                try:
                    await storage.put(extra_key, page_buffer.getvalue(), "application/pdf")
                except Exception:
                    pass  # Non-critical if storage fails

                zf.writestr(filename, page_buffer.getvalue())

            except Exception as e:
                logger.warning("Failed to add extra page to ZIP", extra={"error": str(e)})

    zip_buffer.seek(0)
    return StreamingResponse(
        iter([zip_buffer.getvalue()]),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="extra_pages_{request_id}.zip"',
        },
    )


async def _check_has_results(request_id: uuid.UUID, db: AsyncSession) -> None:
    """Raise 400 if no results exist for this request."""
    q = select(func.count(ReconciliationResult.id)).where(ReconciliationResult.request_id == request_id)
    count = (await db.execute(q)).scalar_one()
    if count == 0:
        raise HTTPException(status_code=400, detail="NO_RESULTS")
