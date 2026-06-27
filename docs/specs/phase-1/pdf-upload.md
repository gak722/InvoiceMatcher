# Spec: PDF Upload & Metadata

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.3.1–1.3.3 |
| **Depends on** | [request-lifecycle](./request-lifecycle.md) |
| **PRD ref** | §3.1 |

## Summary

Accept single or batch PDF uploads per request, store files, and record metadata including page count.

## User stories

- As an **Analyst**, I want to upload multiple invoice PDFs to the same request so they are analyzed together.

## API contract

### POST /api/requests/{requestId}/pdfs

**Content-Type:** `multipart/form-data`

| Field | Type | Required |
|-------|------|----------|
| `files` | file[] | yes (1 or more) |

**Response 200:**
```json
{
  "uploaded": [
    {
      "id": "...",
      "file_name": "invoices_batch1.pdf",
      "page_count": 24,
      "file_path": "requests/.../pdfs/invoices_batch1.pdf",
      "created_at": "..."
    }
  ],
  "failed": []
}
```

Partial success: if one file in batch fails validation, include in `failed` with reason; successfully uploaded files remain stored.

**Errors (whole request):**

| Status | Code | When |
|--------|------|------|
| 400 | `NO_FILES` | Empty multipart |
| 404 | `NOT_FOUND` | Unknown request |
| 413 | `FILE_TOO_LARGE` | Any file > 50 MB |

### GET /api/requests/{requestId}/pdfs

**Response 200:**
```json
{
  "items": [
    {
      "id": "...",
      "file_name": "inv.pdf",
      "page_count": 10,
      "size_bytes": 1048576,
      "created_at": "..."
    }
  ]
}
```

## Functional requirements

| ID | Requirement |
|----|-------------|
| FR-1.3.1 | Accept multiple files in one request |
| FR-1.3.2 | Compute `page_count` on upload (pypdf or pdfplumber page count) |
| FR-1.3.3 | All PDFs linked to `request_id` |
| FR-1.3.4 | Sanitize filenames (no path separators; dedupe if same name: append `_1`, `_2`) |

## Storage

- Key: `requests/{request_id}/pdfs/{filename}`
- Do **not** parse order IDs on upload (parsing happens in analyze flow)

## Acceptance criteria

- [ ] Single PDF upload succeeds
- [ ] Batch of 5 PDFs returns 5 entries
- [ ] `page_count` matches actual PDF pages
- [ ] Non-PDF file rejected with clear error in `failed` array
- [ ] List endpoint returns all PDFs for request

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Upload 3 valid PDFs | 3 records in DB + storage |
| T2 | Upload 51 MB PDF | 413 |
| T3 | Upload `.exe` | Entry in `failed` |

## Out of scope

- PDF text extraction on upload
- Virus scanning
- Per-PDF delete (optional future)
