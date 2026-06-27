# Phase 1 — MVP Core Reconciliation (Overview)

| Field | Value |
|-------|-------|
| **Duration** | 4–6 weeks |
| **Depends on** | Phase 0 complete |
| **Blocks** | Phase 2 |

## Goal

Deliver the full user journey **synchronously**: create request → upload order file + PDFs → run analysis → view results → export. Single implicit admin; no login.

## Feature specs (implement in order)

1. [request-lifecycle](./request-lifecycle.md)
2. [order-upload](./order-upload.md)
3. [pdf-upload](./pdf-upload.md)
4. [pdf-parsing](./pdf-parsing.md) + [reconciliation](./reconciliation.md) (services before wiring analyze)
5. [file-download](./file-download.md)
6. [export](./export.md)
7. [frontend-explorer](./frontend-explorer.md)
8. [non-functional](./non-functional.md)

## Out of scope

- Auth, background workers, S3, PDF previews, manual correction, Excel export, notifications

## Exit criteria

- [ ] Full workflow in UI without API tools
- [ ] Sample data (1 CSV + 3 PDFs) reconciles correctly
- [ ] Delete removes all DB rows and files
- [ ] Invalid order file returns actionable error
- [ ] ~100 PDF pages analyzes in < 2 minutes

## Handoff to Phase 2

Parse and reconcile logic must be extractable pure functions/services. Phase 2 wraps them in workers without rewriting rules.
