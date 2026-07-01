"""Pydantic schemas for sticker grid imposition."""

from typing import Literal

from pydantic import BaseModel, Field


class CropRectSchema(BaseModel):
    left: float = Field(..., description="Left edge in PDF points (from page left)")
    top: float = Field(..., description="Top edge in PDF points (from page top)")
    width: float = Field(..., gt=0)
    height: float = Field(..., gt=0)


class PageConfigSchema(BaseModel):
    preset: Literal["A4", "Letter", "Legal", "Custom"] = "A4"
    width_mm: float = Field(210.0, gt=0)
    height_mm: float = Field(297.0, gt=0)


class MarginConfigSchema(BaseModel):
    left: float = Field(5.0, ge=0)
    right: float = Field(5.0, ge=0)
    top: float = Field(5.0, ge=0)
    bottom: float = Field(5.0, ge=0)


class GapConfigSchema(BaseModel):
    x: float = Field(2.0, ge=0)
    y: float = Field(2.0, ge=0)


class StickerGridConfigSchema(BaseModel):
    crop: CropRectSchema
    page: PageConfigSchema
    margin: MarginConfigSchema
    gap: GapConfigSchema
    alignment: Literal["left", "center", "right"] = "left"
    source_page_width_pt: float | None = None
    source_page_height_pt: float | None = None
    source_page_count: int = Field(1, ge=0)


class StickerPositionSchema(BaseModel):
    index: int
    row: int
    column: int
    x_mm: float
    y_mm: float
    width_mm: float
    height_mm: float


class LayoutPreviewResponse(BaseModel):
    columns: int
    rows: int
    stickers_per_page: int
    output_page_count: int
    total_stickers: int
    page_width_mm: float
    page_height_mm: float
    grid_start_x_mm: float
    margin_left_mm: float
    margin_top_mm: float
    margin_right_mm: float
    margin_bottom_mm: float
    gap_x_mm: float
    gap_y_mm: float
    alignment: str
    positions: list[StickerPositionSchema]
