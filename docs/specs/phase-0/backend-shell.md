# Spec: Backend Shell

| Field | Value |
|-------|-------|
| **Phase** | 0 |
| **Requirement IDs** | 0.2 |
| **Depends on** | [project-layout](./project-layout.md) |
| **PRD ref** | §6, §8 |

## Summary

Bootstrap the API service with health check, structured logging, and uniform error responses. Stack choice (FastAPI or Express) is made here and not changed later.

## Stack decision

Pick **one**:

| Option | Stack |
|--------|-------|
| A (recommended for PDF parsing) | Python 3.11+ · FastAPI · Uvicorn |
| B | Node.js 20+ · Express · TypeScript |

Document the choice in `backend/README.md`.

## Functional requirements

### FR-0.2.1 Health endpoint

```
GET /api/health
```

**Response 200:**
```json
{
  "status": "ok",
  "version": "0.0.1",
  "database": "connected"
}
```

- `database` is `"connected"` when a simple query succeeds; `"disconnected"` otherwise (still 200 with degraded flag, or 503—document choice).

### FR-0.2.2 Structured logging

Every request log line includes:

- `timestamp` (ISO 8601)
- `level` (INFO, WARN, ERROR)
- `request_id` (UUID, from header `X-Request-ID` or generated)
- `method`, `path`, `status_code`, `duration_ms`

Log to stdout (JSON format preferred for production).

### FR-0.2.3 Global error handling

All unhandled errors return JSON:

```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "An unexpected error occurred",
    "request_id": "..."
  }
}
```

| HTTP | Code | When |
|------|------|------|
| 400 | `VALIDATION_ERROR` | Invalid input |
| 404 | `NOT_FOUND` | Unknown route or resource |
| 500 | `INTERNAL_ERROR` | Unhandled exception |

Never return HTML error pages from API routes.

### FR-0.2.4 API prefix

All routes under `/api/*`. Non-API routes (if any) excluded from JSON error wrapper.

## Acceptance criteria

- [ ] `GET /api/health` returns 200 with JSON body
- [ ] Invalid route returns 404 JSON with `request_id`
- [ ] Logs include `request_id` on every request
- [ ] Backend starts via documented command (`uvicorn` or `npm run dev`)

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | `GET /api/health` | 200, `status: ok` |
| T2 | `GET /api/unknown` | 404 JSON |
| T3 | Send `X-Request-ID: abc` | Response/logs use `abc` |

## Out of scope

- Authentication middleware
- File upload handlers
- CORS production tuning (basic dev CORS OK)
