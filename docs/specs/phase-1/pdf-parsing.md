# Spec: PDF Parsing (Synchronous)

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.4.1–1.4.4 |
| **Depends on** | [pdf-upload](./pdf-upload.md), [storage](../phase-0/storage.md) |
| **PRD ref** | §3.2, §12 |

## Summary

Extract order IDs from each PDF page using `pdfplumber` and a fixed regex. Invoked during analyze (not on upload). Results stored in `pdf_pages`.

## User stories

- As an **Analyst**, I want order IDs read from each invoice page automatically.

## Core algorithm

```python
import re
import pdfplumber

ORDER_ID_PATTERN = re.compile(r'(?:OD|0D)\d{18}')

def extract_order_ids_from_pdf(pdf_path: str) -> dict[int, str | None]:
    """Returns {page_number (0-based): order_id or None}."""
    page_to_id = {}
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            matches = ORDER_ID_PATTERN.findall(text)
            page_to_id[i] = matches[0] if matches else None
    return page_to_id
```

## Service interface

```python
def parse_request_pdfs(request_id: str) -> ParseResult:
    """
    For each pdf_file in request:
      - Load from storage to temp path (or stream)
      - Extract per-page IDs
      - Upsert pdf_pages rows
    Returns: total_pages, parsed_pages, pages_without_id
    """
```

## Functional requirements

| ID | Requirement |
|----|-------------|
| FR-1.4.1 | Regex `(?:OD|0D)\d{18}` — first match per page wins |
| FR-1.4.2 | One `pdf_pages` row per page; `page_number` 0-based |
| FR-1.4.3 | No match → `extracted_order_id = null`, `is_parsed = true` |
| FR-1.4.4 | Re-parse deletes existing `pdf_pages` for that `pdf_file_id` before insert |
| FR-1.4.5 | Module is pure/testable; no HTTP in parser |

## Data written

| Column | Value |
|--------|-------|
| `pdf_file_id` | FK |
| `page_number` | 0..n-1 |
| `extracted_order_id` | string or null |
| `is_parsed` | true |

## Acceptance criteria

- [ ] Unit test: sample PDF text fixtures return expected IDs
- [ ] Unit test: page with no OD pattern → null ID, still parsed
- [ ] Unit test: `0D` prefix (zero) matches
- [ ] Integration: parse populates `pdf_pages` for all files in request

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Page text `OD123456789012345678` | Extracted |
| T2 | Two matches on page | First match used |
| T3 | 10-page PDF | 10 `pdf_pages` rows |

## Out of scope

- OCR for scanned PDFs
- Configurable regex (future)
- Manual overrides (Phase 3)
