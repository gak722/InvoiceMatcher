'use client';

import type { LayoutPreviewResponse } from '@/lib/sticker-grid/types';

interface LayoutPreviewProps {
  layout: LayoutPreviewResponse | null;
  loading?: boolean;
  error?: string | null;
}

export default function LayoutPreview({ layout, loading, error }: LayoutPreviewProps) {
  if (loading) {
    return (
      <div className="flex h-80 items-center justify-center rounded-lg border bg-white text-sm text-gray-500">
        Calculating layout…
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        {error}
      </div>
    );
  }

  if (!layout) {
    return (
      <div className="flex h-80 items-center justify-center rounded-lg border bg-white text-sm text-gray-400">
        Upload a PDF and select a sticker area to preview the grid.
      </div>
    );
  }

  const aspect = layout.page_width_mm / layout.page_height_mm;
  const svgWidth = 320;
  const svgHeight = svgWidth / aspect;
  const scale = svgWidth / layout.page_width_mm;

  return (
    <div className="rounded-lg border bg-white p-4">
      <div className="mb-3 flex flex-wrap gap-3 text-xs text-gray-600">
        <span>
          <strong>{layout.columns}</strong> × <strong>{layout.rows}</strong> grid
        </span>
        <span>
          <strong>{layout.stickers_per_page}</strong> per page
        </span>
        <span>
          <strong>{layout.output_page_count}</strong> output pages
        </span>
        <span>
          <strong>{layout.total_stickers}</strong> stickers total
        </span>
      </div>

      <svg
        width={svgWidth}
        height={svgHeight}
        viewBox={`0 0 ${layout.page_width_mm} ${layout.page_height_mm}`}
        className="mx-auto block border border-gray-200 bg-gray-50"
        role="img"
        aria-label="Grid layout preview"
      >
        {/* Page */}
        <rect
          x={0}
          y={0}
          width={layout.page_width_mm}
          height={layout.page_height_mm}
          fill="#ffffff"
          stroke="#d1d5db"
        />

        {/* Printable area */}
        <rect
          x={layout.margin_left_mm}
          y={layout.margin_top_mm}
          width={layout.page_width_mm - layout.margin_left_mm - layout.margin_right_mm}
          height={layout.page_height_mm - layout.margin_top_mm - layout.margin_bottom_mm}
          fill="none"
          stroke="#93c5fd"
          strokeDasharray="2 2"
        />

        {layout.positions.map((pos) => (
          <rect
            key={pos.index}
            x={pos.x_mm}
            y={pos.y_mm}
            width={pos.width_mm}
            height={pos.height_mm}
            fill="#dbeafe"
            stroke="#2563eb"
            strokeWidth={0.3 / scale}
            rx={0.5}
          />
        ))}
      </svg>
    </div>
  );
}
