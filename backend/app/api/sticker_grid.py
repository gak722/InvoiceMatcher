"""Sticker grid imposition API — layout preview and PDF generation."""

import io
import json
import logging
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from starlette.responses import Response

from app.core.auth import get_analyst_or_admin, get_current_user
from app.models.user import User
from app.schemas.sticker_grid import (
    LayoutPreviewResponse,
    MarginConfigSchema,
    StickerGridConfigSchema,
    StickerPositionSchema,
)
from app.services.sticker_grid.imposition import generate_imposed_pdf
from app.services.sticker_grid.layout import (
    CropRect,
    GapConfig,
    LayoutValidationError,
    MarginConfig,
    PageConfig,
    compute_layout,
)
from app.services.sticker_grid.units import pt_to_mm

logger = logging.getLogger("api")
router = APIRouter(tags=["sticker-grid"])

MAX_PDF_SIZE = 100 * 1024 * 1024  # 100 MB


def _to_internal_config(body: StickerGridConfigSchema) -> tuple[CropRect, PageConfig, MarginConfig, GapConfig, str]:
    crop = CropRect(
        left=body.crop.left,
        top=body.crop.top,
        width=body.crop.width,
        height=body.crop.height,
    )
    page = PageConfig(
        preset=body.page.preset,
        width_mm=body.page.width_mm,
        height_mm=body.page.height_mm,
    )
    margin = MarginConfig(
        left=body.margin.left,
        right=body.margin.right,
        top=body.margin.top,
        bottom=body.margin.bottom,
    )
    gap = GapConfig(x=body.gap.x, y=body.gap.y)
    return crop, page, margin, gap, body.alignment


def _layout_to_response(layout, margin: MarginConfigSchema) -> LayoutPreviewResponse:
    return LayoutPreviewResponse(
        columns=layout.columns,
        rows=layout.rows,
        stickers_per_page=layout.stickers_per_page,
        output_page_count=layout.output_page_count,
        total_stickers=layout.total_stickers,
        page_width_mm=layout.page_width_mm,
        page_height_mm=layout.page_height_mm,
        grid_start_x_mm=layout.grid_start_x_mm,
        margin_left_mm=pt_to_mm(layout.margin_left_pt),
        margin_top_mm=pt_to_mm(layout.margin_top_pt),
        margin_right_mm=margin.right,
        margin_bottom_mm=margin.bottom,
        gap_x_mm=pt_to_mm(layout.gap_x_pt),
        gap_y_mm=pt_to_mm(layout.gap_y_pt),
        alignment=layout.alignment,
        positions=[
            StickerPositionSchema(
                index=p.index,
                row=p.row,
                column=p.column,
                x_mm=p.x_mm,
                y_mm=pt_to_mm(layout.page_height_pt - p.y_pt - p.height_pt),
                width_mm=p.width_mm,
                height_mm=p.height_mm,
            )
            for p in layout.positions_first_page
        ],
    )


@router.post("/api/sticker-grid/preview", response_model=LayoutPreviewResponse)
async def preview_layout(
    body: StickerGridConfigSchema,
    _current_user: User = Depends(get_current_user),
) -> LayoutPreviewResponse:
    """Return grid layout for live SVG preview. Same algorithm used for PDF generation."""
    crop, page, margin, gap, alignment = _to_internal_config(body)
    try:
        layout = compute_layout(
            crop=crop,
            page=page,
            margin=margin,
            gap=gap,
            alignment=alignment,  # type: ignore[arg-type]
            source_page_width_pt=body.source_page_width_pt,
            source_page_height_pt=body.source_page_height_pt,
            source_page_count=body.source_page_count,
        )
    except LayoutValidationError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": str(exc)}) from exc

    return _layout_to_response(layout, body.margin)


@router.post("/api/sticker-grid/generate")
async def generate_sticker_grid(
    file: UploadFile = File(...),
    config: str = Form(...),
    _current_user: User = Depends(get_analyst_or_admin),
) -> Response:
    """Crop every source page and impose stickers onto a grid PDF."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="A PDF file is required.")

    try:
        config_data = StickerGridConfigSchema.model_validate(json.loads(config))
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Invalid config JSON.") from exc

    file_bytes = await file.read()
    if len(file_bytes) > MAX_PDF_SIZE:
        raise HTTPException(status_code=413, detail="PDF exceeds 100 MB limit.")
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Empty PDF file.")

    crop, page, margin, gap, alignment = _to_internal_config(config_data)

    import pypdf

    try:
        reader = pypdf.PdfReader(io.BytesIO(file_bytes), strict=False)
        if len(reader.pages) == 0:
            raise HTTPException(status_code=400, detail="PDF has no pages.")
        first = reader.pages[0]
        source_w = float(first.mediabox.width)
        source_h = float(first.mediabox.height)
        page_count = len(reader.pages)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read PDF.") from exc

    try:
        layout = compute_layout(
            crop=crop,
            page=page,
            margin=margin,
            gap=gap,
            alignment=alignment,  # type: ignore[arg-type]
            source_page_width_pt=source_w,
            source_page_height_pt=source_h,
            source_page_count=page_count,
        )
    except LayoutValidationError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": str(exc)}) from exc

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = Path(tmp.name)

    try:
        pdf_bytes = generate_imposed_pdf(tmp_path, layout, crop)
    except Exception as exc:
        logger.exception("sticker_grid.generate_failed")
        raise HTTPException(status_code=500, detail="Failed to generate PDF.") from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    out_name = Path(file.filename).stem + "_grid.pdf"
    logger.info(
        "sticker_grid.generated",
        extra={
            "source_pages": page_count,
            "output_pages": layout.output_page_count,
            "columns": layout.columns,
            "rows": layout.rows,
        },
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{out_name}"'},
    )
