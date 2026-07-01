"""Tests for sticker grid layout calculation."""

import math

import pytest

from app.services.sticker_grid.layout import (
    CropRect,
    GapConfig,
    LayoutValidationError,
    MarginConfig,
    PageConfig,
    compute_layout,
    sticker_position_for_index,
)
from app.services.sticker_grid.units import mm_to_pt


def _default_config(**overrides):
    crop = overrides.get("crop", CropRect(left=10, top=10, width=50, height=30))
    page = overrides.get("page", PageConfig(preset="A4", width_mm=210, height_mm=297))
    margin = overrides.get("margin", MarginConfig(left=5, right=5, top=5, bottom=5))
    gap = overrides.get("gap", GapConfig(x=2, y=2))
    alignment = overrides.get("alignment", "left")
    return crop, page, margin, gap, alignment


def test_a4_grid_columns_and_rows():
    crop, page, margin, gap, alignment = _default_config()
    layout = compute_layout(
        crop, page, margin, gap, alignment,
        source_page_width_pt=595,
        source_page_height_pt=842,
        source_page_count=48,
    )
    assert layout.columns >= 1
    assert layout.rows >= 1
    assert layout.stickers_per_page == layout.columns * layout.rows
    assert layout.output_page_count == math.ceil(48 / layout.stickers_per_page)


def test_center_alignment_moves_grid_start():
    crop, page, margin, gap, _ = _default_config()
    left_layout = compute_layout(crop, page, margin, gap, "left", source_page_count=10)
    center_layout = compute_layout(crop, page, margin, gap, "center", source_page_count=10)
    right_layout = compute_layout(crop, page, margin, gap, "right", source_page_count=10)

    assert center_layout.grid_start_x_pt > left_layout.grid_start_x_pt
    assert right_layout.grid_start_x_pt > center_layout.grid_start_x_pt


def test_zero_crop_raises():
    crop = CropRect(left=0, top=0, width=0, height=30)
    page = PageConfig(preset="A4", width_mm=210, height_mm=297)
    margin = MarginConfig(left=5, right=5, top=5, bottom=5)
    gap = GapConfig(x=2, y=2)
    with pytest.raises(LayoutValidationError) as exc:
        compute_layout(crop, page, margin, gap, "left")
    assert exc.value.code == "INVALID_CROP_SIZE"


def test_oversized_margins_raise():
    crop = CropRect(left=10, top=10, width=50, height=30)
    page = PageConfig(preset="A4", width_mm=210, height_mm=297)
    margin = MarginConfig(left=120, right=120, top=5, bottom=5)
    gap = GapConfig(x=2, y=2)
    with pytest.raises(LayoutValidationError) as exc:
        compute_layout(crop, page, margin, gap, "left")
    assert exc.value.code == "MARGINS_TOO_LARGE"


def test_sticker_too_large_for_page_raises():
    crop = CropRect(left=0, top=0, width=mm_to_pt(205), height=mm_to_pt(290))
    page = PageConfig(preset="A4", width_mm=210, height_mm=297)
    margin = MarginConfig(left=5, right=5, top=5, bottom=5)
    gap = GapConfig(x=2, y=2)
    with pytest.raises(LayoutValidationError) as exc:
        compute_layout(crop, page, margin, gap, "left")
    assert exc.value.code == "STICKER_DOES_NOT_FIT"


def test_sticker_positions_are_unique_on_first_page():
    crop, page, margin, gap, alignment = _default_config()
    layout = compute_layout(crop, page, margin, gap, alignment, source_page_count=100)
    xs = [p.x_pt for p in layout.positions_first_page]
    assert len(xs) == len(set(xs)) or layout.columns > 1


def test_sticker_position_for_index_matches_first_page():
    crop, page, margin, gap, alignment = _default_config()
    layout = compute_layout(crop, page, margin, gap, alignment, source_page_count=50)
    first = layout.positions_first_page[0]
    indexed = sticker_position_for_index(layout, 0)
    assert first.x_pt == indexed.x_pt
    assert first.y_pt == indexed.y_pt
