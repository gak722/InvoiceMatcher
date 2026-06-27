# Spec: PDF Preview & Explorer UX

| Field | Value |
|-------|-------|
| **Phase** | 3 |
| **Requirement IDs** | 3.1.1–3.1.4 |
| **Depends on** | Phase 2 complete |
| **PRD ref** | §3.4, §9 |

## Summary

Add visual previews for invoice PDFs and extra pages, single-page download, and combined extra-pages PDF export.

## User stories

- As an **Analyst**, I want to preview extra PDF pages in the browser before exporting.
- As an **Analyst**, I want one combined PDF of all extra pages for sharing.

## API contract

### GET /api/requests/{requestId}/pdfs/{pdfId}/preview

**Response 200:** `image/png` or `image/jpeg` — first page thumbnail (max width 400px).

Generate on demand or cache in storage at `requests/{id}/previews/{pdf_id}.png`.

### GET /api/requests/{requestId}/pages/{pageId}/preview

Thumbnail of specific page (for extra pages list).

### GET /api/requests/{requestId}/pages/{pageId}/download

Single-page PDF download (extra page without full ZIP).

### GET /api/requests/{requestId}/export/extra?format=pdf

**Query:** `format=zip` (default, Phase 1) | `format=pdf` (combined)

**Response 200 (pdf):** `application/pdf` — all extra pages concatenated in order.

## Frontend

### Invoice PDFs section
- Thumbnail column in PDF table
- Click thumbnail → modal with embedded PDF viewer (`<iframe>` or `react-pdf`)

### Extra pages tab
- Row: order ID, source file, page #, thumbnail, actions (Preview, Download page)
- Preview opens side panel or modal with page render

## Technical notes

- Thumbnail generation: `pdf2image` + poppler, or render first page via pdf.js on client
- Combined PDF: `pypdf` merge of stored `extra_pages/*.pdf` files

## Acceptance criteria

- [ ] Each uploaded PDF shows thumbnail in list
- [ ] Extra page preview matches correct page
- [ ] Single page download is one page only
- [ ] Combined PDF export contains all extra pages

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | 5 extra pages → combined PDF | 5 pages in one file |
| T2 | Preview page 7 | Shows page 7 content |
| T3 | PDF with 50 pages | Thumbnail generates < 3s |

## Out of scope

- Full-document OCR preview
- Annotations on PDF
