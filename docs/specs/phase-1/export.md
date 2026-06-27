# Spec: Export

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.6.1–1.6.3 |
| **Depends on** | [reconciliation](./reconciliation.md) |
| **PRD ref** | §3.5, §12 |

## Summary

Download reconciliation outputs: missing order IDs as CSV, extra PDF pages as a ZIP of single-page PDFs.

## User stories

- As an **Analyst**, I want to export missing orders and extra pages for the finance team.

## API contract

### GET /api/requests/{requestId}/export/missing

**Precondition:** Analysis completed with `missing_count > 0` (or allow empty file with headers only—document choice).

**Response 200:**
- `Content-Type: text/csv`
- `Content-Disposition: attachment; filename="missing_{request_id}.csv"`

**CSV columns:**
```
request_id,request_name,order_id,exported_at
```

### GET /api/requests/{requestId}/export/extra

**Response 200:**
- `Content-Type: application/zip`
- `Content-Disposition: attachment; filename="extra_pages_{request_id}.zip"`

**ZIP contents:** one PDF per extra page:
```
error_OD123456789012345678.pdf
error_OD999999999999999999.pdf
```

If order ID null on extra page (edge case), use `error_unknown_page_{pdf_page_id}.pdf`.

**Errors:**

| Status | Code | When |
|--------|------|------|
| 400 | `NO_RESULTS` | Analysis not run |
| 404 | `NOT_FOUND` | Unknown request |

## Extra page generation

**When:** During analyze (recommended) or on first export—pick one and document in code.

**How:**
1. For each `extra_in_pdf` result, extract single page from source PDF using `pypdf`
2. Save to `requests/{request_id}/extra_pages/error_{order_id}.pdf`
3. Reuse stored files on subsequent exports

```python
# Conceptual
from pypdf import PdfReader, PdfWriter

def extract_page_to_pdf(source_path: str, page_number: int, dest_path: str):
    reader = PdfReader(source_path)
    writer = PdfWriter()
    writer.add_page(reader.pages[page_number])
    with open(dest_path, "wb") as f:
        writer.write(f)
```

## Acceptance criteria

- [ ] CSV opens in Excel with correct row count
- [ ] ZIP contains one PDF per extra page; each PDF is single-page
- [ ] Filenames follow `error_{OrderID}.pdf` pattern
- [ ] Export with zero extras returns empty ZIP or 400—document behavior

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | 3 missing IDs | CSV 3 data rows + header |
| T2 | 2 extra pages | ZIP with 2 PDFs |
| T3 | Export before analyze | 400 `NO_RESULTS` |

## Out of scope

- Excel format for missing (Phase 3)
- Combined single PDF for all extras (Phase 3)
- HTML/PDF report (Phase 3)
