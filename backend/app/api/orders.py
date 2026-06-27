"""Order file upload, download, and preview endpoints."""

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import StreamingResponse

from app.core.auth import get_analyst_or_admin, get_current_user
from app.db.session import get_db
from app.models import OrderRow, Request, User
from app.schemas.order import OrderPreviewResponse, OrderUploadResponse
from app.services.order_parser import parse_order_file
from app.storage import get_storage_backend, order_file_key

logger = logging.getLogger("api")
router = APIRouter(tags=["orders"])

MAX_ORDER_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_ORDER_EXTENSIONS = {".csv", ".xlsx", ".xls"}
BATCH_SIZE = 500


@router.post("/api/requests/{request_id}/orders")
async def upload_order_file(
    request_id: uuid.UUID,
    file: UploadFile,
    current_user: User = Depends(get_analyst_or_admin),
    order_id_column: str = Form("Order Id"),
    db: AsyncSession = Depends(get_db),
) -> OrderUploadResponse:
    """Upload an order file (CSV or Excel) for a request."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    if req.order_file_path is not None:
        raise HTTPException(status_code=409, detail="Request already has an order file")

    # Validate extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_ORDER_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{ext}'. Allowed: {', '.join(ALLOWED_ORDER_EXTENSIONS)}",
        )

    # Read & size check
    file_bytes = await file.read()
    if len(file_bytes) > MAX_ORDER_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Max {MAX_ORDER_FILE_SIZE // (1024 * 1024)} MB",
        )

    # Parse
    try:
        rows, columns, skipped = parse_order_file(file_bytes, file.filename, order_id_column)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not rows:
        raise HTTPException(status_code=400, detail="No valid order rows found in file")

    # Persist rows
    order_rows = []
    for i, row in enumerate(rows):
        order_id = row.pop("__order_id__", "")
        raw_data = {k: v for k, v in row.items()}
        order_rows.append(
            OrderRow(
                id=uuid.uuid4(),
                request_id=request_id,
                order_id=order_id,
                raw_data=raw_data,
                row_number=i + 1,
            )
        )

    # Batch insert
    for batch_start in range(0, len(order_rows), BATCH_SIZE):
        batch = order_rows[batch_start : batch_start + BATCH_SIZE]
        db.add_all(batch)
    await db.flush()

    # Store file
    safe_filename = _sanitize_filename(file.filename)
    key = order_file_key(str(request_id), safe_filename)
    storage = get_storage_backend()
    await storage.put(key, file_bytes)

    # Update request record
    req.order_file_name = safe_filename
    req.order_file_path = key
    await db.flush()

    logger.info(
        "order.uploaded",
        extra={
            "event": "order.uploaded",
            "request_id": str(request_id),
            "row_count": len(order_rows),
            "file_name": safe_filename,
        },
    )

    return OrderUploadResponse(
        request_id=request_id,
        order_file_name=safe_filename,
        row_count=len(order_rows),
        columns=[c for c in columns if c != "__order_id__"],
    )


@router.get("/api/requests/{request_id}/orders")
async def download_order_file(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Download the original order file."""
    req = await db.get(Request, request_id)
    if req is None or req.order_file_path is None:
        raise HTTPException(status_code=404, detail="No order file found")

    storage = get_storage_backend()
    if not await storage.exists(req.order_file_path):
        raise HTTPException(status_code=404, detail="Order file not found in storage")

    file_stream = await storage.get(req.order_file_path)
    media_type = _content_type(req.order_file_name)

    return StreamingResponse(
        iter([file_stream.read()]),
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{req.order_file_name}"',
        },
    )


@router.get("/api/requests/{request_id}/orders/preview")
async def preview_order_data(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrderPreviewResponse:
    """Preview first 100 rows of order data."""
    req = await db.get(Request, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    # Get total count
    count_q = select(func.count(OrderRow.id)).where(OrderRow.request_id == request_id)
    total = (await db.execute(count_q)).scalar_one()

    # Get first 100 rows
    stmt = select(OrderRow).where(OrderRow.request_id == request_id).order_by(OrderRow.row_number).limit(100)
    result = await db.execute(stmt)
    rows = result.scalars().all()

    columns: list[str] = []
    data_rows: list[dict] = []
    if rows:
        first = rows[0]
        if first.raw_data:
            columns = list(first.raw_data.keys())
        for row in rows:
            data_rows.append({"order_id": row.order_id, **(row.raw_data or {})})

    return OrderPreviewResponse(
        columns=columns,
        rows=data_rows,
        total_rows=total,
        preview_limit=100,
    )


def _sanitize_filename(filename: str) -> str:
    """Remove path separators and control characters."""
    name = Path(filename).name  # strips any dir components
    # Remove null bytes and control chars
    name = "".join(c for c in name if c.isprintable() and c not in "/\\")
    return name if name else "unnamed_file"


def _content_type(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    return {
        ".csv": "text/csv",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xls": "application/vnd.ms-excel",
    }.get(ext, "application/octet-stream")
