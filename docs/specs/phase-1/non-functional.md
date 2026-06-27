# Spec: Non-Functional (MVP)

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.9 |
| **Depends on** | All Phase 1 features |
| **PRD ref** | §4, §13, §14 |

## Summary

Input validation, file size limits, structured action logging, and production deployment notes for the MVP.

## Functional requirements

### FR-1.9.1 Upload validation

| Asset | Max size | Allowed types |
|-------|----------|---------------|
| Order file | 10 MB | `.csv`, `.xlsx`, `.xls` |
| PDF | 50 MB per file | `application/pdf` |

- Reject before writing to storage when possible
- Return `413 FILE_TOO_LARGE` with limit in message

### FR-1.9.2 Security (MVP baseline)

- Sanitize filenames (strip paths, control chars)
- Parameterized SQL only (ORM/query builder)
- No public unauthenticated access to files in production deployment guide
- CORS: allow frontend origin only in production config

### FR-1.9.3 Structured action logging

Log at INFO (JSON):

| Action | Fields |
|--------|--------|
| `request.created` | request_id |
| `order.uploaded` | request_id, row_count, file_name |
| `pdf.uploaded` | request_id, pdf_id, file_name, page_count |
| `analysis.started` | request_id |
| `analysis.completed` | request_id, summary, duration_ms |
| `analysis.failed` | request_id, error |
| `request.deleted` | request_id |

### FR-1.9.4 Performance targets (MVP)

| Metric | Target |
|--------|--------|
| 100 PDF pages analyze | < 2 minutes (dev hardware) |
| 50k order rows import | < 60 seconds |

### FR-1.9.5 Deployment notes

Document in `docs/deployment-mvp.md` (or README section):

- HTTPS termination (reverse proxy)
- Env vars for production
- Local disk storage path persistence (volume mount)

## Acceptance criteria

- [ ] Oversized upload rejected with 413
- [ ] Logs emit structured JSON for all actions in table above
- [ ] No secrets in repository
- [ ] Deployment doc exists

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | 11 MB CSV | 413 |
| T2 | Complete workflow | All log actions present |

## Out of scope

- Rate limiting (Phase 3)
- DB audit table (Phase 3)
- Auth (Phase 2)
