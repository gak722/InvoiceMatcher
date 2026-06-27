# Spec: Reconciliation & Analysis

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.5.1–1.5.6 |
| **Depends on** | [order-upload](./order-upload.md), [pdf-parsing](./pdf-parsing.md) |
| **PRD ref** | §3.3, §12 |

## Summary

Synchronously parse all PDFs, compare order ID sets, persist mismatches, and expose paginated results.

## User stories

- As an **Analyst**, I want to run matching analysis and see missing orders vs extra PDF pages.

## API contract

### POST /api/requests/{requestId}/analyze

**Preconditions:**
- Request has order file with ≥1 `order_rows`
- Request has ≥1 `pdf_files`

**Response 200 (blocking until complete):**
```json
{
  "request_id": "...",
  "status": "completed",
  "summary": {
    "order_count": 500,
    "pdf_page_count": 480,
    "matched_count": 477,
    "missing_count": 23,
    "extra_count": 3,
    "unparsed_pages": 2
  },
  "duration_ms": 45000
}
```

**Errors:**

| Status | Code | When |
|--------|------|------|
| 400 | `MISSING_ORDER_FILE` | No order rows |
| 400 | `MISSING_PDFS` | No PDFs |
| 404 | `NOT_FOUND` | Unknown request |
| 500 | `ANALYSIS_FAILED` | Parse error; request → `error` |

**Status transitions:** `uploaded`/`completed` → `processing` → `completed` | `error`

### GET /api/requests/{requestId}/results

**Query:**

| Param | Default | Description |
|-------|---------|-------------|
| `type` | — | `missing_in_pdf` or `extra_in_pdf` (required) |
| `page` | 1 | |
| `page_size` | 50 | max 200 |

**Response 200 (missing):**
```json
{
  "type": "missing_in_pdf",
  "items": [
    { "order_id": "OD123456789012345678", "created_at": "..." }
  ],
  "total": 23,
  "page": 1,
  "page_size": 50
}
```

**Response 200 (extra):**
```json
{
  "type": "extra_in_pdf",
  "items": [
    {
      "order_id": "OD999999999999999999",
      "pdf_file_name": "inv.pdf",
      "page_number": 4,
      "pdf_page_id": "...",
      "created_at": "..."
    }
  ],
  "total": 3,
  "page": 1,
  "page_size": 50
}
```

## Reconciliation algorithm

```python
def reconcile(request_id: str) -> ReconcileSummary:
    excel_ids = set(get_order_ids_from_db(request_id))
    pdf_pages = get_all_pdf_pages(request_id)  # list of (page_id, order_id|None)

    pdf_ids_with_page = {p.id: p.extracted_order_id for p in pdf_pages if p.extracted_order_id}
    pdf_ids_set = set(pdf_ids_with_page.values())

    missing = excel_ids - pdf_ids_set
    extra_pages = {page_id: oid for page_id, oid in pdf_ids_with_page.items() if oid not in excel_ids}

    # Clear prior reconciliation_results for request_id
    save_missing(request_id, missing)
    save_extra(request_id, extra_pages)
```

## Functional requirements

| ID | Requirement |
|----|-------------|
| FR-1.5.1 | Single HTTP request blocks until done (MVP) |
| FR-1.5.2 | Set comparison as above |
| FR-1.5.3 | `extra_in_pdf` rows link `pdf_page_id` |
| FR-1.5.5 | Re-run clears old `reconciliation_results` then recomputes |
| FR-1.5.6 | Results only available after successful analyze |

## Acceptance criteria

- [ ] Known fixture: 10 orders, 8 in PDFs → 2 missing, 0 extra
- [ ] Extra PDF page with unknown ID appears in extra list
- [ ] Re-analyze updates counts idempotently
- [ ] Request without PDFs returns 400

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Perfect match | missing=0, extra=0 |
| T2 | Order in Excel only | missing_in_pdf |
| T3 | ID on PDF not in Excel | extra_in_pdf with page ref |
| T4 | Second analyze | Old results replaced |

## Out of scope

- Async job_id (Phase 2)
- `reconcile_only` without re-parse (Phase 3)
