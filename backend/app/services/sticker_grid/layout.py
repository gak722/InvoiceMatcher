"""Grid layout calculation — single source of truth for preview and PDF generation."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from app.services.sticker_grid.units import mm_to_pt, pt_to_mm

Alignment = Literal["left", "center", "right"]

PAGE_PRESETS_MM: dict[str, tuple[float, float]] = {
    "A4": (210.0, 297.0),
    "Letter": (215.9, 279.4),
    "Legal": (215.9, 355.6),
}


@dataclass(frozen=True)
class CropRect:
    left: float
    top: float
    width: float
    height: float


@dataclass(frozen=True)
class PageConfig:
    preset: str
    width_mm: float
    height_mm: float


@dataclass(frozen=True)
class MarginConfig:
    left: float
    right: float
    top: float
    bottom: float


@dataclass(frozen=True)
class GapConfig:
    x: float
    y: float


@dataclass(frozen=True)
class StickerPosition:
    index: int
    row: int
    column: int
    x_pt: float
    y_pt: float
    width_pt: float
    height_pt: float

    @property
    def x_mm(self) -> float:
        return pt_to_mm(self.x_pt)

    @property
    def y_mm(self) -> float:
        return pt_to_mm(self.y_pt)

    @property
    def width_mm(self) -> float:
        return pt_to_mm(self.width_pt)

    @property
    def height_mm(self) -> float:
        return pt_to_mm(self.height_pt)


@dataclass(frozen=True)
class LayoutResult:
    page_width_mm: float
    page_height_mm: float
    page_width_pt: float
    page_height_pt: float
    sticker_width_pt: float
    sticker_height_pt: float
    columns: int
    rows: int
    stickers_per_page: int
    grid_start_x_pt: float
    margin_left_pt: float
    margin_top_pt: float
    gap_x_pt: float
    gap_y_pt: float
    alignment: Alignment
    output_page_count: int
    total_stickers: int
    positions_first_page: list[StickerPosition]

    @property
    def grid_start_x_mm(self) -> float:
        return pt_to_mm(self.grid_start_x_pt)


class LayoutValidationError(ValueError):
    """Raised when layout parameters are invalid."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def resolve_page_size_mm(page: PageConfig) -> tuple[float, float]:
    if page.preset in PAGE_PRESETS_MM and page.preset != "Custom":
        return PAGE_PRESETS_MM[page.preset]
    return page.width_mm, page.height_mm


def validate_crop(
    crop: CropRect,
    source_page_width_pt: float | None,
    source_page_height_pt: float | None,
) -> None:
    if crop.width <= 0 or crop.height <= 0:
        raise LayoutValidationError("INVALID_CROP_SIZE", "Crop width and height must be greater than zero.")

    if source_page_width_pt is not None and source_page_height_pt is not None:
        if crop.left < 0 or crop.top < 0:
            raise LayoutValidationError("CROP_OUT_OF_BOUNDS", "Crop rectangle must be within the page bounds.")
        if crop.left + crop.width > source_page_width_pt + 0.01:
            raise LayoutValidationError("CROP_OUT_OF_BOUNDS", "Crop width extends beyond the right edge of the page.")
        if crop.top + crop.height > source_page_height_pt + 0.01:
            raise LayoutValidationError("CROP_OUT_OF_BOUNDS", "Crop height extends beyond the bottom edge of the page.")


def validate_margins(page_width_mm: float, page_height_mm: float, margin: MarginConfig) -> None:
    if margin.left + margin.right >= page_width_mm:
        raise LayoutValidationError(
            "MARGINS_TOO_LARGE",
            "Left and right margins exceed the page width.",
        )
    if margin.top + margin.bottom >= page_height_mm:
        raise LayoutValidationError(
            "MARGINS_TOO_LARGE",
            "Top and bottom margins exceed the page height.",
        )


def compute_layout(
    crop: CropRect,
    page: PageConfig,
    margin: MarginConfig,
    gap: GapConfig,
    alignment: Alignment,
    *,
    source_page_width_pt: float | None = None,
    source_page_height_pt: float | None = None,
    source_page_count: int = 1,
) -> LayoutResult:
    """Calculate grid dimensions and sticker positions for the first output page."""
    validate_crop(crop, source_page_width_pt, source_page_height_pt)

    page_width_mm, page_height_mm = resolve_page_size_mm(page)
    validate_margins(page_width_mm, page_height_mm, margin)

    page_width_pt = mm_to_pt(page_width_mm)
    page_height_pt = mm_to_pt(page_height_mm)

    sticker_width_pt = crop.width
    sticker_height_pt = crop.height

    margin_left_pt = mm_to_pt(margin.left)
    margin_right_pt = mm_to_pt(margin.right)
    margin_top_pt = mm_to_pt(margin.top)
    margin_bottom_pt = mm_to_pt(margin.bottom)
    gap_x_pt = mm_to_pt(gap.x)
    gap_y_pt = mm_to_pt(gap.y)

    available_width = page_width_pt - margin_left_pt - margin_right_pt
    available_height = page_height_pt - margin_top_pt - margin_bottom_pt

    if sticker_width_pt + gap_x_pt <= 0:
        columns = 0
    else:
        columns = math.floor((available_width + gap_x_pt) / (sticker_width_pt + gap_x_pt))

    if sticker_height_pt + gap_y_pt <= 0:
        rows = 0
    else:
        rows = math.floor((available_height + gap_y_pt) / (sticker_height_pt + gap_y_pt))

    if columns <= 0 or rows <= 0:
        raise LayoutValidationError(
            "STICKER_DOES_NOT_FIT",
            "Sticker size does not fit within the printable area with the current margins and gaps.",
        )

    stickers_per_page = columns * rows
    grid_content_width = columns * sticker_width_pt + (columns - 1) * gap_x_pt
    remaining_horizontal = available_width - grid_content_width

    if alignment == "left":
        grid_start_x_pt = margin_left_pt
    elif alignment == "center":
        grid_start_x_pt = margin_left_pt + remaining_horizontal / 2
    else:
        grid_start_x_pt = margin_left_pt + remaining_horizontal

    total_stickers = max(source_page_count, 0)
    output_page_count = math.ceil(total_stickers / stickers_per_page) if total_stickers > 0 else 0

    positions: list[StickerPosition] = []
    for cell in range(stickers_per_page):
        row = cell // columns
        col = cell % columns
        x_pt = grid_start_x_pt + col * (sticker_width_pt + gap_x_pt)
        # PDF origin is bottom-left; row 0 is at the top margin.
        y_pt = page_height_pt - margin_top_pt - row * (sticker_height_pt + gap_y_pt) - sticker_height_pt
        positions.append(
            StickerPosition(
                index=cell,
                row=row,
                column=col,
                x_pt=x_pt,
                y_pt=y_pt,
                width_pt=sticker_width_pt,
                height_pt=sticker_height_pt,
            )
        )

    return LayoutResult(
        page_width_mm=page_width_mm,
        page_height_mm=page_height_mm,
        page_width_pt=page_width_pt,
        page_height_pt=page_height_pt,
        sticker_width_pt=sticker_width_pt,
        sticker_height_pt=sticker_height_pt,
        columns=columns,
        rows=rows,
        stickers_per_page=stickers_per_page,
        grid_start_x_pt=grid_start_x_pt,
        margin_left_pt=margin_left_pt,
        margin_top_pt=margin_top_pt,
        gap_x_pt=gap_x_pt,
        gap_y_pt=gap_y_pt,
        alignment=alignment,
        output_page_count=output_page_count,
        total_stickers=total_stickers,
        positions_first_page=positions,
    )


def sticker_position_for_index(layout: LayoutResult, sticker_index: int) -> StickerPosition:
    """Position of sticker *sticker_index* on its output page (0-based across all stickers)."""
    cell = sticker_index % layout.stickers_per_page
    row = cell // layout.columns
    col = cell % layout.columns
    x_pt = layout.grid_start_x_pt + col * (layout.sticker_width_pt + layout.gap_x_pt)
    y_pt = (
        layout.page_height_pt
        - layout.margin_top_pt
        - row * (layout.sticker_height_pt + layout.gap_y_pt)
        - layout.sticker_height_pt
    )
    return StickerPosition(
        index=cell,
        row=row,
        column=col,
        x_pt=x_pt,
        y_pt=y_pt,
        width_pt=layout.sticker_width_pt,
        height_pt=layout.sticker_height_pt,
    )
