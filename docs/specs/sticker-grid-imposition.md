# PDF Sticker Grid Imposition — Feature Specification

| Field | Value |
|-------|-------|
| **Status** | Implemented |
| **Route** | `/tools/sticker-grid` |
| **API prefix** | `/api/sticker-grid` |
| **PRD ref** | §3.7 (new) |

## Feature overview

Convert a PDF with one sticker/barcode per page into an optimized printable PDF where stickers are arranged in a grid on A4 (or configurable) pages.

**Critical constraint:** Original sticker size is preserved. Stickers are never scaled—only repositioned.

## User workflow

1. User uploads the source PDF.
2. Display the first page (PDF.js).
3. User selects the sticker area by drawing/resizing a rectangle on the first page.
4. Store the crop area (PDF points).
5. Display a live preview of the grid layout (SVG, driven by backend layout API).
6. User configures page layout (page size, margins, spacing, alignment).
7. Generate the optimized PDF (backend).
8. Download the generated PDF.

The crop selection is performed **once** on the first page and applied to **every** page in the source PDF.

## UI requirements

### PDF preview (PDF.js)

- Zoom and pan
- Responsive, high-quality rendering
- Editable crop overlay (drag, resize)
- Display width, height, X, Y in millimetres
- Coordinates stored in **PDF points** immediately after editing

### Layout configuration

| Setting | Options | Units |
|---------|---------|-------|
| Page size | A4, Letter, Legal, Custom (W×H) | mm |
| Margins | left, right, top, bottom | mm |
| Gap | horizontal, vertical | mm |
| Alignment | left, center, right | horizontal only |

Vertical placement always starts from the top margin.

### Live preview

SVG showing output page, sticker positions, rows, columns, stickers per page. Updates when crop, margins, gaps, or page size change.

**Layout math runs only on the backend** (`POST /api/sticker-grid/preview`) so preview and generated PDF are identical.

### Persistence

`localStorage` restores last used crop, margins, gaps, page size, and alignment.

## API contract

### POST /api/sticker-grid/preview

**Auth:** authenticated user

**Request body:**
```json
{
  "crop": { "left": 120.5, "top": 82.1, "width": 180.0, "height": 72.0 },
  "page": { "preset": "A4", "width_mm": 210, "height_mm": 297 },
  "margin": { "left": 5, "right": 5, "top": 5, "bottom": 5 },
  "gap": { "x": 2, "y": 2 },
  "alignment": "center",
  "source_page_width_pt": 595.28,
  "source_page_height_pt": 841.89,
  "source_page_count": 100
}
```

`crop` values are in PDF points. Margins, gaps, and page dimensions are in millimetres.

### POST /api/sticker-grid/generate

**Auth:** analyst or admin

**Content-Type:** `multipart/form-data`

| Field | Type |
|-------|------|
| `file` | PDF |
| `config` | JSON string (same shape as preview) |

**Response:** `application/pdf` attachment

## Grid calculation (single source of truth)

Implemented in `backend/app/services/sticker_grid/layout.py`.

```
available_width  = page_width  - margin_left - margin_right
available_height = page_height - margin_top  - margin_bottom

columns = floor((available_width  + gap_x) / (sticker_width  + gap_x))
rows    = floor((available_height + gap_y) / (sticker_height + gap_y))
```

If `columns == 0` or `rows == 0` → validation error.

**Alignment** (horizontal):

- `left` — grid starts at left margin
- `center` — grid centered in remaining horizontal space
- `right` — grid aligned to right margin

**Sticker placement** (PDF bottom-left origin for output):

```
page_index = floor(i / stickers_per_page)
cell       = i % stickers_per_page
row        = floor(cell / columns)
column     = cell % columns
x          = grid_start_x + column * (sticker_width + gap_x)
y          = page_height - margin_top - row * (sticker_height + gap_y) - sticker_height
```

## Unit conversion

```
1 mm = 72 / 25.4 PDF points
```

Frontend displays mm; backend converts for all PDF operations.

## Validation

Reject generation when:

- Crop width or height is zero
- Crop exceeds source page bounds
- Sticker cannot fit printable area (zero rows/columns)
- Margins exceed page size

## Performance

- Process source PDF page-by-page (constant memory vs page count)
- Do not rasterize vector content
- Support thousands of source pages

## Acceptance criteria

- [ ] Sticker selected once from first page; same crop on every page
- [ ] No scaling; sticker size equals crop size
- [ ] Grid auto-calculated; page count minimized
- [ ] Live preview matches generated PDF
- [ ] Vector quality preserved
- [ ] Large PDFs process without loading all pages into memory
- [ ] Configuration persisted in localStorage

## Architecture

| Layer | Responsibility |
|-------|----------------|
| Frontend | PDF.js render, crop UI, config form, SVG preview, upload/download |
| Backend | Layout algorithm, validation, crop + impose with pypdf |
| Shared logic | Layout exists **once** in Python; frontend calls preview API |
