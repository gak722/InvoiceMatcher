"""PDF imposition — crop stickers and merge onto grid pages."""

from __future__ import annotations

import io
import logging
from pathlib import Path

import pypdf
from pypdf import PageObject, PdfReader, PdfWriter, Transformation

from app.services.sticker_grid.layout import (
    CropRect,
    LayoutResult,
    compute_layout,
    sticker_position_for_index,
)

logger = logging.getLogger(__name__)


def _page_height_pt(page: PageObject) -> float:
    box = page.mediabox
    return float(box.height)


def _page_width_pt(page: PageObject) -> float:
    box = page.mediabox
    return float(box.width)


def extract_cropped_sticker(
    source_page: PageObject,
    crop: CropRect,
    source_height_pt: float,
) -> PageObject:
    """
    Extract the crop region as a new page object without scaling.

    *crop* uses top-left origin (same as PDF.js viewport).
    """
    bottom = source_height_pt - crop.top - crop.height
    left = crop.left

    sticker = PageObject.create_blank_page(width=crop.width, height=crop.height)
    transform = Transformation().translate(tx=-left, ty=-bottom)
    sticker.merge_transformed_page(source_page, transform, expand=False)
    return sticker


def generate_imposed_pdf(
    source_path: Path | io.BytesIO,
    layout: LayoutResult,
    crop: CropRect,
) -> bytes:
    """
    Stream through source pages one at a time and write an imposed PDF.

    Memory use is O(1) relative to page count (one source page + one output page in flight).
    """
    reader = PdfReader(source_path, strict=False)
    writer = PdfWriter()
    page_count = len(reader.pages)

    if page_count == 0:
        raise ValueError("Source PDF has no pages.")

    output_page: PageObject | None = None
    stickers_on_current = 0

    for sticker_index in range(page_count):
        if stickers_on_current == 0:
            output_page = PageObject.create_blank_page(
                width=layout.page_width_pt,
                height=layout.page_height_pt,
            )
            stickers_on_current = 0

        source_page = reader.pages[sticker_index]
        source_h = _page_height_pt(source_page)
        sticker = extract_cropped_sticker(source_page, crop, source_h)
        pos = sticker_position_for_index(layout, sticker_index)

        assert output_page is not None
        output_page.merge_translated_page(sticker, pos.x_pt, pos.y_pt)

        stickers_on_current += 1
        if stickers_on_current >= layout.stickers_per_page:
            writer.add_page(output_page)
            output_page = None
            stickers_on_current = 0

    if output_page is not None:
        writer.add_page(output_page)

    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def build_layout_from_source(
    source_path: Path | io.BytesIO,
    crop: CropRect,
    page_config,
    margin_config,
    gap_config,
    alignment: str,
) -> tuple[LayoutResult, int]:
    """Read source metadata and compute layout."""
    reader = PdfReader(source_path, strict=False)
    if len(reader.pages) == 0:
        raise ValueError("Source PDF has no pages.")

    first = reader.pages[0]
    source_w = _page_width_pt(first)
    source_h = _page_height_pt(first)
    page_count = len(reader.pages)

    layout = compute_layout(
        crop=crop,
        page=page_config,
        margin=margin_config,
        gap=gap_config,
        alignment=alignment,  # type: ignore[arg-type]
        source_page_width_pt=source_w,
        source_page_height_pt=source_h,
        source_page_count=page_count,
    )
    return layout, page_count
