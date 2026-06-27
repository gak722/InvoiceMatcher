# Phase 2 — Async, Scale & Auth (Overview)

| Field | Value |
|-------|-------|
| **Duration** | 3–4 weeks |
| **Depends on** | Phase 1 complete |
| **Blocks** | Phase 3 |

## Goal

Move PDF parsing and reconciliation to background workers, add progress tracking and in-app notifications, enable multi-user roles, and deploy with S3 object storage.

## Feature specs (implement in order)

1. Refactor: ensure parse/reconcile are importable services (no HTTP inside)
2. [background-processing](./background-processing.md)
3. [notifications](./notifications.md) + frontend progress (partially in [frontend-updates](./frontend-updates.md))
4. [s3-storage](./s3-storage.md)
5. [auth](./auth.md) — gate all routes
6. [large-files](./large-files.md) (if needed for limits)
7. [frontend-updates](./frontend-updates.md)
8. [operations](./operations.md)

## Schema additions

- `users` table
- Optional on `pdf_pages`: `corrected_order_id`, `corrected_by`, `corrected_at`, `is_manually_reviewed` (nullable, for Phase 3)
- `requests.error_message` for failed jobs

## Out of scope

- PDF thumbnails, manual correction UI, audit log UI, email/webhooks

## Exit criteria

- [ ] Analyze returns immediately with `job_id`; UI shows progress
- [ ] 1000 PDF pages in < 2 minutes (worker env)
- [ ] Admin / Analyst / Viewer enforced on API
- [ ] S3 works in staging; local dev unchanged
- [ ] Parse retries; failures visible on request detail

## Handoff to Phase 3

Async pipeline and auth are stable. Schema supports manual overrides without migration blockers.
