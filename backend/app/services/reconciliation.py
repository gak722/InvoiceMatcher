"""Reconciliation service — compares order IDs against PDF-extracted IDs."""

import logging
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.models import OrderRow, PDFFile, PDFPage, ReconciliationResult, Request
from app.services.pdf_parser import parse_all_pdfs_for_request, parse_all_pdfs_for_request_sync

logger = logging.getLogger("api")


async def run_reconciliation(
    request_id: uuid.UUID,
    db: AsyncSession,
) -> dict:
    """Run full reconciliation for a request: parse PDFs, compare, persist results.

    Extra page PDFs are generated on first export, not during analyze.
    Returns summary dict with counts.
    """
    req = await db.get(Request, request_id)
    if req is None:
        raise ValueError("Request not found")

    # Get order rows
    order_stmt = select(OrderRow).where(OrderRow.request_id == request_id)
    order_result = await db.execute(order_stmt)
    order_rows = order_result.scalars().all()
    excel_ids: set[str] = {r.order_id for r in order_rows if r.order_id}

    # Get PDF files
    pdf_stmt = select(PDFFile).where(PDFFile.request_id == request_id).options(selectinload(PDFFile.pages))
    pdf_result = await db.execute(pdf_stmt)
    pdf_files = pdf_result.scalars().all()

    # Parse all PDFs
    parse_results = await parse_all_pdfs_for_request(list(pdf_files))

    # Clear old pdf_pages for these files (re-parse)
    for pdf_file in pdf_files:
        await db.execute(delete(PDFPage).where(PDFPage.pdf_file_id == pdf_file.id))

    # Insert new pdf_pages
    pdf_page_ids: dict[int, dict[int, uuid.UUID]] = {}
    total_pages = 0
    pages_without_id = 0

    for pdf_idx, pdf_file in enumerate(pdf_files):
        page_to_id = parse_results.get(pdf_idx, {})
        pdf_page_ids[pdf_idx] = {}
        for page_num, order_id in page_to_id.items():
            page = PDFPage(
                id=uuid.uuid4(),
                pdf_file_id=pdf_file.id,
                page_number=page_num,
                extracted_order_id=order_id,
                is_parsed=True,
            )
            db.add(page)
            pdf_page_ids[pdf_idx][page_num] = page.id
            total_pages += 1
            if not order_id:
                pages_without_id += 1

    await db.flush()

    # Build extracted ID set with page references
    extracted_ids_with_pages: dict[str, list[dict]] = {}
    for pdf_idx, pdf_file in enumerate(pdf_files):
        pages = pdf_page_ids.get(pdf_idx, {})
        for page_num, page_id in pages.items():
            order_id = parse_results.get(pdf_idx, {}).get(page_num)
            if order_id:
                extracted_ids_with_pages.setdefault(order_id, []).append(
                    {
                        "page_id": page_id,
                        "pdf_file_id": pdf_file.id,
                        "pdf_file_name": pdf_file.file_name,
                        "page_number": page_num,
                    }
                )

    extracted_ids_set = set(extracted_ids_with_pages.keys())

    # Compute mismatches
    missing_ids = excel_ids - extracted_ids_set
    extra_ids = extracted_ids_set - excel_ids

    # Clear old reconciliation results
    await db.execute(delete(ReconciliationResult).where(ReconciliationResult.request_id == request_id))

    # Insert missing results
    for oid in missing_ids:
        db.add(
            ReconciliationResult(
                id=uuid.uuid4(),
                request_id=request_id,
                order_id=oid,
                mismatch_type="missing_in_pdf",
            )
        )

    # Insert extra results
    for oid in extra_ids:
        for ref in extracted_ids_with_pages.get(oid, []):
            db.add(
                ReconciliationResult(
                    id=uuid.uuid4(),
                    request_id=request_id,
                    order_id=oid,
                    mismatch_type="extra_in_pdf",
                    pdf_page_id=ref["page_id"],
                )
            )

    # Update request status
    req.status = "completed"
    await db.flush()

    summary = {
        "order_count": len(excel_ids),
        "pdf_page_count": total_pages,
        "matched_count": len(excel_ids & extracted_ids_set),
        "missing_count": len(missing_ids),
        "extra_count": len(extra_ids),
        "unparsed_pages": pages_without_id,
    }

    logger.info(
        "analysis.completed",
        extra={"event": "analysis.completed", "request_id": str(request_id), **summary},
    )

    return summary


# ── Sync variant (for background worker) ────────────────────────

def run_reconciliation_sync(
    request_id: uuid.UUID,
    db: Session,
) -> dict:
    """Sync version of run_reconciliation — uses sync session & sync parser."""
    req = db.get(Request, request_id)
    if req is None:
        raise ValueError("Request not found")

    # Get order rows
    order_rows = db.execute(
        select(OrderRow).where(OrderRow.request_id == request_id)
    ).scalars().all()
    excel_ids: set[str] = {r.order_id for r in order_rows if r.order_id}

    # Get PDF files
    pdf_files = db.execute(
        select(PDFFile).where(PDFFile.request_id == request_id).options(selectinload(PDFFile.pages))
    ).scalars().all()

    # Parse all PDFs (sync)
    parse_results = parse_all_pdfs_for_request_sync(list(pdf_files))

    # Clear old pdf_pages for these files (re-parse)
    for pdf_file in pdf_files:
        db.execute(delete(PDFPage).where(PDFPage.pdf_file_id == pdf_file.id))

    # Insert new pdf_pages
    pdf_page_ids: dict[int, dict[int, uuid.UUID]] = {}
    total_pages = 0
    pages_without_id = 0

    for pdf_idx, pdf_file in enumerate(pdf_files):
        page_to_id = parse_results.get(pdf_idx, {})
        pdf_page_ids[pdf_idx] = {}
        for page_num, order_id in page_to_id.items():
            page = PDFPage(
                id=uuid.uuid4(),
                pdf_file_id=pdf_file.id,
                page_number=page_num,
                extracted_order_id=order_id,
                is_parsed=True,
            )
            db.add(page)
            pdf_page_ids[pdf_idx][page_num] = page.id
            total_pages += 1
            if not order_id:
                pages_without_id += 1

    db.flush()

    # Build extracted ID set with page references
    extracted_ids_with_pages: dict[str, list[dict]] = {}
    for pdf_idx, pdf_file in enumerate(pdf_files):
        pages = pdf_page_ids.get(pdf_idx, {})
        for page_num, page_id in pages.items():
            order_id = parse_results.get(pdf_idx, {}).get(page_num)
            if order_id:
                extracted_ids_with_pages.setdefault(order_id, []).append(
                    {
                        "page_id": page_id,
                        "pdf_file_id": pdf_file.id,
                        "pdf_file_name": pdf_file.file_name,
                        "page_number": page_num,
                    }
                )

    extracted_ids_set = set(extracted_ids_with_pages.keys())

    # Compute mismatches
    missing_ids = excel_ids - extracted_ids_set
    extra_ids = extracted_ids_set - excel_ids

    # Clear old reconciliation results
    db.execute(delete(ReconciliationResult).where(ReconciliationResult.request_id == request_id))

    # Insert missing results
    for oid in missing_ids:
        db.add(
            ReconciliationResult(
                id=uuid.uuid4(),
                request_id=request_id,
                order_id=oid,
                mismatch_type="missing_in_pdf",
            )
        )

    # Insert extra results
    for oid in extra_ids:
        for ref in extracted_ids_with_pages.get(oid, []):
            db.add(
                ReconciliationResult(
                    id=uuid.uuid4(),
                    request_id=request_id,
                    order_id=oid,
                    mismatch_type="extra_in_pdf",
                    pdf_page_id=ref["page_id"],
                )
            )

    # Update request status
    req.status = "completed"
    db.flush()

    summary = {
        "order_count": len(excel_ids),
        "pdf_page_count": total_pages,
        "matched_count": len(excel_ids & extracted_ids_set),
        "missing_count": len(missing_ids),
        "extra_count": len(extra_ids),
        "unparsed_pages": pages_without_id,
    }

    logger.info(
        "analysis.completed",
        extra={"event": "analysis.completed", "request_id": str(request_id), **summary},
    )

    return summary
