# Spec: File Download

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.7.1–1.7.2 |
| **Depends on** | [order-upload](./order-upload.md), [pdf-upload](./pdf-upload.md) |
| **PRD ref** | §8 |

## Summary

Allow downloading the original order file and individual invoice PDFs.

## API contract

### GET /api/requests/{requestId}/orders

**Response 200:**
- Streams file bytes from storage
- `Content-Type`: detected from extension (`text/csv`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, etc.)
- `Content-Disposition: attachment; filename="{order_file_name}"`

**404:** No order file uploaded or unknown request.

### GET /api/requests/{requestId}/pdfs/{pdfId}/download

**Response 200:** PDF stream with original `file_name`.

**404:** Unknown pdf id or request mismatch.

*(List endpoint is defined in pdf-upload spec: `GET /api/requests/{id}/pdfs`)*

## Functional requirements

| ID | Requirement |
|----|-------------|
| FR-1.7.1 | Order download returns exact uploaded bytes |
| FR-1.7.2 | PDF download validates `pdfId` belongs to `requestId` |
| FR-1.7.3 | No directory traversal via filename |

## Acceptance criteria

- [ ] Downloaded order file matches uploaded checksum
- [ ] PDF download works for each file in list
- [ ] Cross-request pdf id returns 404

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Download after upload | 200, correct filename |
| T2 | No order file | 404 |
| T3 | Wrong request/pdf combo | 404 |

## Out of scope

- Signed URLs (Phase 2 S3)
- Inline PDF preview (Phase 3)
