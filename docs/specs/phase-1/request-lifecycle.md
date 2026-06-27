# Spec: Request Lifecycle

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.1.1–1.1.4 |
| **Depends on** | Phase 0 [database](../phase-0/database.md), [storage](../phase-0/storage.md) |
| **PRD ref** | §3.1, §8, US-2, US-6 |

## Summary

CRUD operations for reconciliation **requests**—the container grouping one order file and multiple PDFs under a UUID.

## User stories

- As an **Analyst**, I want a new request ID when starting a batch so files stay grouped.
- As an **Admin**, I want to delete a request and all related data when no longer needed.

## API contract

### POST /api/requests

**Request:**
```json
{ "name": "June 2026 Invoices" }
```

**Response 201:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "June 2026 Invoices",
  "status": "uploaded",
  "created_at": "2026-06-27T10:00:00Z",
  "updated_at": "2026-06-27T10:00:00Z"
}
```

- `name` optional; default null
- `status` always `uploaded` on create

### GET /api/requests

**Query:** `page` (default 1), `page_size` (default 20, max 100)

**Response 200:**
```json
{
  "items": [
    {
      "id": "...",
      "name": "June 2026 Invoices",
      "status": "completed",
      "order_file_name": "orders.csv",
      "pdf_count": 5,
      "has_results": true,
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 42,
  "page": 1,
  "page_size": 20
}
```

### GET /api/requests/{id}

**Response 200:**
```json
{
  "id": "...",
  "name": "...",
  "status": "uploaded",
  "order_file_name": "orders.csv",
  "order_file_path": "requests/.../orders/orders.csv",
  "pdfs": [
    { "id": "...", "file_name": "inv1.pdf", "page_count": 10, "created_at": "..." }
  ],
  "has_results": false,
  "result_summary": null,
  "created_at": "...",
  "updated_at": "..."
}
```

When `has_results` is true, include:
```json
"result_summary": { "missing_count": 3, "extra_count": 1 }
```

**Response 404:** `NOT_FOUND` if id invalid.

### DELETE /api/requests/{id}

**Response 204:** No body.

**Behavior:**
1. Delete all storage keys under `requests/{id}/` via storage `list` + `delete`
2. CASCADE delete DB rows (requests → children)

**Response 404:** Unknown id.

## Functional requirements

| ID | Requirement |
|----|-------------|
| FR-1.1.1 | UUID v4 primary key |
| FR-1.1.2 | List sorted by `created_at` descending |
| FR-1.1.3 | Detail includes PDF list and analysis summary |
| FR-1.1.4 | Delete is idempotent for storage (missing files OK) |

## Acceptance criteria

- [ ] Create → list shows new request
- [ ] Detail reflects uploads after order/PDF specs implemented
- [ ] Delete removes DB + all files under request prefix
- [ ] Invalid UUID format returns 400

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | POST without name | 201, name null |
| T2 | DELETE existing request | 204, GET returns 404 |
| T3 | GET unknown id | 404 JSON |

## Out of scope

- `created_by` user FK (Phase 2)
- Soft delete / archive
