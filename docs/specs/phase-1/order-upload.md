# Spec: Order File Upload & Import

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.2.1–1.2.6 |
| **Depends on** | [request-lifecycle](./request-lifecycle.md) |
| **PRD ref** | §3.1, §3.2, §13 |

## Summary

Upload Excel or CSV order files, validate structure, parse rows into `order_rows`, and store the original file.

## User stories

- As an **Analyst**, I want to upload my order list so the system can compare it against invoice PDFs.

## API contract

### POST /api/requests/{requestId}/orders

**Content-Type:** `multipart/form-data`

| Field | Type | Required |
|-------|------|----------|
| `file` | file | yes |
| `order_id_column` | string | no (default `Order Id`) |

**Accepted MIME/extensions:** `.csv`, `.xlsx`, `.xls`

**Response 200:**
```json
{
  "request_id": "...",
  "order_file_name": "orders.csv",
  "row_count": 1523,
  "columns": ["Order Id", "Customer", "Amount"]
}
```

**Errors:**

| Status | Code | When |
|--------|------|------|
| 400 | `INVALID_FILE_TYPE` | Wrong extension |
| 400 | `MISSING_ORDER_COLUMN` | Column not found |
| 400 | `EMPTY_FILE` | No data rows |
| 413 | `FILE_TOO_LARGE` | > 10 MB |
| 404 | `NOT_FOUND` | Unknown request |
| 409 | `ORDER_FILE_EXISTS` | Request already has order file (replace not allowed in MVP—or document replace behavior) |

**MVP rule:** One order file per request. Second upload returns 409 unless replace is explicitly implemented (if replace: delete old rows + file first, atomic).

## Parsing rules

### FR-1.2.2 Column detection

- Default column name: `Order Id` (case-insensitive trim)
- Override via `order_id_column` form field
- Column must exist in header row

### FR-1.2.3 Row import

For each data row:

- `order_id` = string value of order ID column (trimmed)
- `raw_data` = JSON object of all columns (header → value)
- `row_number` = 1-based index in file (excluding header)

Skip rows with empty `order_id`; count skipped in response `skipped_empty_count`.

### FR-1.2.6 Performance

- Batch insert (e.g. 500–1000 rows per transaction)
- Target: 50,000 rows imported in < 60 seconds on dev hardware

## Storage

- Key: `requests/{request_id}/orders/{sanitized_filename}`
- Update `requests.order_file_name`, `requests.order_file_path`

## Acceptance criteria

- [ ] Valid CSV with `Order Id` column imports all rows
- [ ] Valid `.xlsx` imports correctly
- [ ] Missing column returns `MISSING_ORDER_COLUMN` with column name hint
- [ ] No partial import on validation failure (transaction rollback)
- [ ] File stored and downloadable (see file-download spec)

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | CSV 100 rows | `row_count: 100` |
| T2 | Column `order id` lowercase | Matches case-insensitive |
| T3 | 10.1 MB file | 413 |
| T4 | `.pdf` uploaded | 400 `INVALID_FILE_TYPE` |

## Out of scope

- Custom delimiter detection beyond CSV standard
- Chunked upload (Phase 2)
