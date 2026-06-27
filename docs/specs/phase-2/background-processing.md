# Spec: Background Processing

| Field | Value |
|-------|-------|
| **Phase** | 2 |
| **Requirement IDs** | 2.1.1–2.1.6 |
| **Depends on** | Phase 1 [pdf-parsing](../phase-1/pdf-parsing.md), [reconciliation](../phase-1/reconciliation.md) |
| **PRD ref** | §6, §8, §10 |

## Summary

Offload analyze work to a Redis-backed worker queue. API enqueues jobs and exposes status polling.

## Stack

| Backend | Worker | Broker |
|---------|--------|--------|
| Python | Celery | Redis |
| Node | BullMQ | Redis |

## API contract changes

### POST /api/requests/{requestId}/analyze

**Response 202:**
```json
{
  "message": "Analysis started",
  "job_id": "abc123-def456",
  "request_id": "..."
}
```

- No longer blocks until complete
- If job already running for request → 409 `ANALYSIS_IN_PROGRESS`

### GET /api/requests/{requestId}/analysis-status

**Response 200:**
```json
{
  "request_id": "...",
  "job_id": "abc123",
  "status": "parsing",
  "progress": {
    "phase": "parsing",
    "current": 45,
    "total": 100,
    "percent": 45
  },
  "error_message": null,
  "started_at": "...",
  "completed_at": null
}
```

**Status enum:** `queued` | `parsing` | `reconciling` | `completed` | `failed`

When `failed`, `error_message` is set; request `status` = `error`.

## Worker job flow

```
1. Set request status → processing
2. parse_request_pdfs(request_id)     # Phase 1 service
3. Update progress during parse (per PDF or per page)
4. reconcile(request_id)              # Phase 1 service
5. Generate extra page PDFs (if done in analyze)
6. Set request status → completed
7. On failure: retry transient errors; else status → error
```

## Retry policy (FR-2.1.5)

| Error type | Action |
|------------|--------|
| Corrupt PDF page / IO timeout | Retry up to 3 times with backoff |
| Missing file in storage | Fail permanently |
| DB connection blip | Retry |

Configurable via `WORKER_MAX_RETRIES` env.

## Job storage

- Redis: job metadata + progress
- Optional `analysis_jobs` DB table for audit (nice-to-have)

## Functional requirements

| ID | Requirement |
|----|-------------|
| FR-2.1.1 | Separate worker process from API |
| FR-2.1.2 | API responds in < 500ms after enqueue |
| FR-2.1.3 | Same parse/reconcile logic as Phase 1 |
| FR-2.1.6 | Original PDFs never deleted on failure |

## Acceptance criteria

- [ ] POST analyze returns 202 with `job_id`
- [ ] Status transitions: queued → parsing → reconciling → completed
- [ ] Failed job sets `error_message` on request
- [ ] Integration test: job completes with same results as Phase 1 sync

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Enqueue + poll until completed | Results match sync |
| T2 | Kill worker mid-job | Job fails or resumes per design |
| T3 | Double-click analyze | 409 or idempotent enqueue |

## Out of scope

- SSE/WebSockets (polling OK for MVP Phase 2)
- Horizontal worker autoscaling config
