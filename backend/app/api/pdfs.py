"""PDF upload, listing, and download endpoints."""

import logging
import uuid
from pathlib import Path

import pypdf
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import StreamingResponse

from app.core.auth import get_analyst_or_admin, get_current_user
from app.db.session import get_db
from app.models import PDFFile, Request, User
from app.schemas.pdf import PDFListItem, PDFListResponse, PDFUploadFailed, PDFUploadItem, PDFUploadResponse
from app.storage import get_storage_backend, pdf_file_key

logger = logging.getLogger("api")
router = APIRouter(tags=["pdfs"])

MAX_PDF_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_PDF_TYPES = {"application/pdf"}
ALLOWED_PDF_EXTENSIONS = {".pdf"}


@router.post("/api/requests/{request_id}/pdfs")
async def upload_pdfs(
    request_id: uuid.UUID,
    files: list[UploadFile],
    current_user: User = Depends(get_analyst_or_admin),
    db: AsyncSession = Depends(get_db),
) -> PDFUploadResponse:
    """Upload one or more PDF files for a request. Partial success supported."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    uploaded: list[PDFUploadItem] = []
    failed: list[PDFUploadFailed] = []
    storage = get_storage_backend()

    # Get existing filenames for dedup
    existing_stmt = select(PDFFile.file_name).where(PDFFile.request_id == request_id)
    existing_result = await db.execute(existing_stmt)
    existing_names: set[str] = set(existing_result.scalars().all())

    for file in files:
        try:
            # Validate type
            if file.content_type and file.content_type not in ALLOWED_PDF_TYPES:
                failed.append(PDFUploadFailed(file_name=file.filename or "unknown", reason="Not a PDF file"))
                continue

            ext = Path(file.filename or "").suffix.lower()
            if ext not in ALLOWED_PDF_EXTENSIONS:
                failed.append(
                    PDFUploadFailed(file_name=file.filename or "unknown", reason=f"Invalid extension '{ext}'")
                )
                continue

            file_bytes = await file.read()
            if len(file_bytes) > MAX_PDF_SIZE:
                failed.append(
                    PDFUploadFailed(
                        file_name=file.filename or "unknown",
                        reason=f"File exceeds {MAX_PDF_SIZE // (1024 * 1024)} MB limit",
                    )
                )
                continue

            # Count pages
            try:
                reader = pypdf.PdfReader(file_bytes)
                page_count = len(reader.pages)
            except Exception:
                page_count = 0

            # Sanitize + dedup filename
            safe_name = _sanitize_filename(file.filename or "unnamed.pdf")
            safe_name = _deduplicate_name(safe_name, existing_names)
            existing_names.add(safe_name)

            # Store file
            key = pdf_file_key(str(request_id), safe_name)
            await storage.put(key, file_bytes)

            # DB record
            pdf_record = PDFFile(
                id=uuid.uuid4(),
                request_id=request_id,
                file_name=safe_name,
                file_path=key,
                page_count=page_count,
            )
            db.add(pdf_record)
            await db.flush()
            await db.refresh(pdf_record)

            uploaded.append(
                PDFUploadItem(
                    id=pdf_record.id,
                    file_name=safe_name,
                    page_count=page_count,
                    file_path=key,
                    created_at=pdf_record.created_at,
                )
            )

            logger.info(
                "pdf.uploaded",
                extra={
                    "event": "pdf.uploaded",
                    "request_id": str(request_id),
                    "pdf_id": str(pdf_record.id),
                    "file_name": safe_name,
                    "page_count": page_count,
                },
            )

        except Exception as e:
            failed.append(PDFUploadFailed(file_name=file.filename or "unknown", reason=str(e)))

    return PDFUploadResponse(uploaded=uploaded, failed=failed)


@router.get("/api/requests/{request_id}/pdfs")
async def list_pdfs(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PDFListResponse:
    """List all PDFs for a request."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    stmt = select(PDFFile).where(PDFFile.request_id == request_id).order_by(PDFFile.created_at)
    result = await db.execute(stmt)
    pdfs = result.scalars().all()

    items = [
        PDFListItem(
            id=p.id,
            file_name=p.file_name,
            page_count=p.page_count,
            size_bytes=None,  # Could be computed from storage if needed
            created_at=p.created_at,
        )
        for p in pdfs
    ]
    return PDFListResponse(items=items)


@router.get("/api/requests/{request_id}/pdfs/{pdf_id}/download")
async def download_pdf(
    request_id: uuid.UUID,
    pdf_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Download a specific PDF file."""
    pdf = await db.get(PDFFile, pdf_id)
    if pdf is None or pdf.request_id != request_id:
        raise HTTPException(status_code=404, detail="PDF not found")

    storage = get_storage_backend()
    if not await storage.exists(pdf.file_path):
        raise HTTPException(status_code=404, detail="PDF file not found in storage")

    file_stream = await storage.get(pdf.file_path)

    return StreamingResponse(
        iter([file_stream.read()]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{pdf.file_name}"',
        },
    )


def _sanitize_filename(filename: str) -> str:
    name = Path(filename).name
    name = "".join(c for c in name if c.isprintable() and c not in "/\\")
    return name if name else "unnamed.pdf"


def _deduplicate_name(name: str, existing: set[str]) -> str:
    """Append _1, _2 etc. if name already exists."""
    if name not in existing:
        return name
    stem = Path(name).stem
    ext = Path(name).suffix
    counter = 1
    while f"{stem}_{counter}{ext}" in existing:
        counter += 1
    return f"{stem}_{counter}{ext}"
