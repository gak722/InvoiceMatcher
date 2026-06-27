"""PDF parsing service — extracts order IDs from invoice PDFs."""

import logging
import re
from io import BytesIO
from pathlib import Path

import pdfplumber

from app.core.config import settings
from app.models import PDFFile
from app.storage import get_storage_backend

logger = logging.getLogger("api")

ORDER_ID_PATTERN = re.compile(r"(?:OD|0D)\d{18}")


def extract_order_ids_from_bytes(pdf_bytes: bytes) -> dict[int, str | None]:
    """Extract order IDs from each page of a PDF.

    Returns {page_number (0-based): order_id or None}.
    Uses first match per page.
    """
    page_to_id: dict[int, str | None] = {}
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            matches = ORDER_ID_PATTERN.findall(text)
            page_to_id[i] = matches[0] if matches else None
    return page_to_id


async def parse_all_pdfs_for_request(
    pdf_files: list[PDFFile],
) -> dict[int, dict[int, str | None]]:
    """Parse all PDFs for a request.

    Returns {pdf_file_index: {page_number: order_id_or_null}}.
    """
    storage = get_storage_backend()
    results: dict[int, dict[int, str | None]] = {}

    for idx, pdf_file in enumerate(pdf_files):
        try:
            if not await storage.exists(pdf_file.file_path):
                logger.warning("PDF file not found in storage", extra={"path": pdf_file.file_path})
                continue

            stream = await storage.get(pdf_file.file_path)
            pdf_bytes = stream.read()
            page_to_id = extract_order_ids_from_bytes(pdf_bytes)
            results[idx] = page_to_id
        except Exception as e:
            logger.error("Failed to parse PDF", extra={"pdf_id": str(pdf_file.id), "error": str(e)})
            results[idx] = {}

    return results


# ── Sync variant (for background worker) ────────────────────────

def parse_all_pdfs_for_request_sync(
    pdf_files: list[PDFFile],
) -> dict[int, dict[int, str | None]]:
    """Sync version that reads files directly from disk."""
    storage_root = Path(settings.storage_local_path).resolve()
    results: dict[int, dict[int, str | None]] = {}

    for idx, pdf_file in enumerate(pdf_files):
        try:
            path = (storage_root / pdf_file.file_path).resolve()
            if not path.exists():
                logger.warning("PDF file not found", extra={"path": pdf_file.file_path})
                continue

            pdf_bytes = path.read_bytes()
            page_to_id = extract_order_ids_from_bytes(pdf_bytes)
            results[idx] = page_to_id
        except Exception as e:
            logger.error("Failed to parse PDF", extra={"pdf_id": str(pdf_file.id), "error": str(e)})
            results[idx] = {}

    return results
