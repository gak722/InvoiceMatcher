# Spec: Audit Logs & Analytics Dashboard

| Field | Value |
|-------|-------|
| **Phase** | 3 |
| **Requirement IDs** | 3.4.1–3.4.3 |
| **Depends on** | Phase 2 [auth](../phase-2/auth.md) |
| **PRD ref** | §4 Auditability, §11 Ph3 |

## Summary

Persist user actions to `audit_logs` and provide an admin dashboard for activity and aggregate metrics.

## User stories

- As an **Admin**, I want an audit trail for who uploaded, analyzed, and deleted requests.
- As an **Admin**, I want overview metrics on reconciliation activity.

## Data model

### `audit_logs`

| Column | Type |
|--------|------|
| `id` | UUID PK |
| `user_id` | UUID FK → users nullable (system actions null) |
| `action` | VARCHAR |
| `resource_type` | VARCHAR |
| `resource_id` | UUID nullable |
| `metadata` | JSONB |
| `created_at` | TIMESTAMPTZ |

Index: `(created_at DESC)`, `(resource_type, resource_id)`.

### Actions to log

| action | resource_type | metadata example |
|--------|---------------|------------------|
| `login` | user | `{ "ip": "..." }` |
| `request.created` | request | `{ "name": "..." }` |
| `order.uploaded` | request | `{ "row_count": 100 }` |
| `pdf.uploaded` | request | `{ "count": 3 }` |
| `analysis.started` | request | `{ "job_id": "..." }` |
| `analysis.completed` | request | `{ "missing": 2, "extra": 1 }` |
| `analysis.failed` | request | `{ "error": "..." }` |
| `export.missing` | request | `{ "format": "csv" }` |
| `export.extra` | request | `{ "format": "zip" }` |
| `export.report` | request | `{ "format": "pdf" }` |
| `page.corrected` | pdf_page | `{ "old": "...", "new": "..." }` |
| `request.deleted` | request | `{}` |

Replace Phase 1 stdout-only logging with dual write: log + `audit_logs` insert.

## API contract

### GET /api/audit-logs

**Auth:** admin

**Query:** `page`, `page_size`, `resource_type`, `resource_id`, `user_id`, `from`, `to`

### GET /api/requests/{requestId}/audit-logs

**Auth:** admin

Chronological trail for one request.

### GET /api/admin/analytics

**Auth:** admin

**Response 200:**
```json
{
  "requests_total": 120,
  "analyses_total": 95,
  "mismatches_last_30_days": {
    "missing_total": 450,
    "extra_total": 89
  },
  "requests_by_status": {
    "uploaded": 5,
    "completed": 100,
    "error": 2
  },
  "recent_activity": [ /* last 20 audit entries */ ]
}
```

## Frontend — Admin dashboard

Route: `/admin` or `/admin/dashboard`

Widgets:
- Total requests / analyses
- Mismatch trend (simple bar or line, last 30 days)
- Recent activity table (user, action, resource, time)
- Link to per-request audit from request detail (admin only)

## Acceptance criteria

- [ ] Every action in table creates `audit_logs` row
- [ ] Request detail shows audit tab for admin
- [ ] Analytics endpoint returns consistent counts vs DB
- [ ] Viewer cannot access audit APIs → 403

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Full workflow | Audit entries for upload, analyze, export |
| T2 | Manual correction | `page.corrected` logged |
| T3 | Filter audit by request_id | Only matching entries |

## Out of scope

- SIEM integration
- Log retention/archival policy automation
