/** Sticker grid types — aligned with backend schemas. */

export type PagePreset = 'A4' | 'Letter' | 'Legal' | 'Custom';
export type Alignment = 'left' | 'center' | 'right';

export interface CropRect {
  left: number;
  top: number;
  width: number;
  height: number;
}

export interface PageConfig {
  preset: PagePreset;
  width_mm: number;
  height_mm: number;
}

export interface MarginConfig {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

export interface GapConfig {
  x: number;
  y: number;
}

export interface StickerGridConfig {
  crop: CropRect;
  page: PageConfig;
  margin: MarginConfig;
  gap: GapConfig;
  alignment: Alignment;
  source_page_width_pt?: number;
  source_page_height_pt?: number;
  source_page_count: number;
}

export interface StickerPosition {
  index: number;
  row: number;
  column: number;
  x_mm: number;
  y_mm: number;
  width_mm: number;
  height_mm: number;
}

export interface LayoutPreviewResponse {
  columns: number;
  rows: number;
  stickers_per_page: number;
  output_page_count: number;
  total_stickers: number;
  page_width_mm: number;
  page_height_mm: number;
  grid_start_x_mm: number;
  margin_left_mm: number;
  margin_top_mm: number;
  margin_right_mm: number;
  margin_bottom_mm: number;
  gap_x_mm: number;
  gap_y_mm: number;
  alignment: string;
  positions: StickerPosition[];
}

export const PAGE_PRESETS: Record<Exclude<PagePreset, 'Custom'>, { width_mm: number; height_mm: number }> = {
  A4: { width_mm: 210, height_mm: 297 },
  Letter: { width_mm: 215.9, height_mm: 279.4 },
  Legal: { width_mm: 215.9, height_mm: 355.6 },
};

export const DEFAULT_CONFIG: StickerGridConfig = {
  crop: { left: 50, top: 50, width: 180, height: 72 },
  page: { preset: 'A4', width_mm: 210, height_mm: 297 },
  margin: { left: 5, right: 5, top: 5, bottom: 5 },
  gap: { x: 2, y: 2 },
  alignment: 'center',
  source_page_count: 1,
};

export const STORAGE_KEY = 'imp_sticker_grid_config';
