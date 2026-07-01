# Development Phases — Invoice Matcher Pro

This document breaks the [PRD](./prd.md) into sequential development phases. Each phase has explicit **scope**, **requirements**, **dependencies**, and **exit criteria** so work can proceed one phase at a time without rework or blocked handoffs.

**Principle:** A phase is complete only when its exit criteria are met. The next phase **extends** what exists; it does not replace core paths built earlier.

---

## Phase Overview

| Phase | Name | Duration (est.) | Outcome |
|-------|------|-----------------|---------|
| 0 | Foundation | 1 week | Runnable dev environment, schema skeleton, API shell |
| 1 | MVP — Core Reconciliation | 4–6 weeks | End-to-end upload → analyze → view → export (sync) |
| 2 | Async, Scale & Auth | 3–4 weeks | Background jobs, progress, roles, production-ready storage |
| 3 | Enhanced UX & Reporting | 3–4 weeks | Previews, manual fixes, reports, audit dashboard |

```mermaid
flowchart LR
    P0[Phase 0\nFoundation] --> P1[Phase 1\nMVP]
    P1 --> P2[Phase 2\nAsync & Auth]
    P2 --> P3[Phase 3\nUX & Reporting]
```

---

## Phase 0: Foundation

**Goal:** Establish project structure, tooling, and empty shells so Phase 1 can focus on features—not bootstrapping.

### Requirements

#### 0.1 Repository & layout
- Monorepo or clearly separated `frontend/` and `backend/` directories.
- Shared environment configuration (`.env.example` with documented variables).
- README with local setup steps (database, storage path, run commands).

#### 0.2 Backend shell
- Choose stack per PRD: **Python FastAPI** or **Node.js + Express** (decide once; do not switch mid-project).
- Health check endpoint: `GET /api/health`.
- Structured logging (request ID, timestamp, level).
- Global error handling and consistent JSON error responses.

#### 0.3 Database
- PostgreSQL connection with migration tool (Alembic, Prisma, or Knex).
- Initial migration creating empty tables (or stubs) aligned with PRD §7:
  - `requests`, `order_rows`, `pdf_files`, `pdf_pages`, `reconciliation_results`
- `users` table optional in Phase 0; add columns in Phase 2.

#### 0.4 File storage abstraction
- Storage interface with two implementations planned:
  - **Local disk** (default for dev and Phase 1).
  - **S3** (stub or no-op; full implementation in Phase 2).
- Path convention: `requests/{request_id}/orders/`, `requests/{request_id}/pdfs/`, `requests/{request_id}/extra_pages/`.

#### 0.5 Frontend shell
- Next.js (or React + Vite) app with routing placeholder.
- API client module (base URL, error handling).
- Minimal layout: header, main content area.

#### 0.6 DevOps (minimal)
- `docker-compose` for PostgreSQL (and Redis placeholder for Phase 2).
- Lint/format config for backend and frontend.

### Out of scope (Phase 0)
- File upload, parsing, analysis, or export.
- Authentication.
- Background workers.

### Exit criteria
- [ ] `docker-compose up` starts PostgreSQL; backend connects and runs migrations.
- [ ] Frontend loads and calls health check successfully.
- [ ] Storage interface exists with local implementation writing to a configurable directory.
- [ ] All PRD tables exist in schema (nullable columns acceptable where logic comes later).

### Handoff to Phase 1
Phase 1 assumes: working DB, storage abstraction, API skeleton, and frontend shell. No feature APIs beyond health check.

---

## Phase 1: MVP — Core Reconciliation

**Goal:** Deliver the full user journey synchronously: create request → upload order file + PDFs → run analysis → view results → export. Single admin user; no login required initially (dev-only or trusted network).

**Depends on:** Phase 0 complete.

### Requirements

#### 1.1 Request lifecycle
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 1.1.1 | `POST /api/requests` creates a request with UUID, optional `name`, status `uploaded`, timestamps | §8, Appendix |
| 1.1.2 | `GET /api/requests` lists requests with metadata: id, name, created_at, status, order file name, PDF count | §3.4, §8 |
| 1.1.3 | `GET /api/requests/{id}` returns full detail including files and whether analysis has been run | §8 |
| 1.1.4 | `DELETE /api/requests/{id}` removes request, DB rows, and stored files (admin action) | §8, US-6 |

#### 1.2 Order file upload & import
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 1.2.1 | `POST /api/requests/{id}/orders` accepts `.xlsx`, `.xls`, `.csv` (multipart) | §3.1 |
| 1.2.2 | Validate presence of order ID column (default `Order Id`, case-insensitive; configurable column name in API body or query) | §13 |
| 1.2.3 | Parse file; persist rows in `order_rows` with `order_id`, `raw_data` (JSONB), `row_number` | §3.2, §7 |
| 1.2.4 | Store original file via storage abstraction; update `requests.order_file_name`, `order_file_path` | §3.1 |
| 1.2.5 | Reject invalid structure with clear error; do not partially import on validation failure | §4 Security |
| 1.2.6 | Support up to 50,000 rows (batch insert; acceptable sync performance for MVP) | §3.2, §4 |

#### 1.3 PDF upload & metadata
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 1.3.1 | `POST /api/requests/{id}/pdfs` accepts single or multiple PDFs | §3.1 |
| 1.3.2 | Store each PDF; record in `pdf_files` with `file_name`, `file_path`, `page_count` | §7 |
| 1.3.3 | Associate all uploads with the given `request_id` | §3.1 |

#### 1.4 PDF parsing (synchronous)
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 1.4.1 | Use `pdfplumber` with regex `(?:OD|0D)\d{18}` per PRD §12 | §3.2, §12 |
| 1.4.2 | For each page, create `pdf_pages` row: `page_number`, `extracted_order_id` (nullable), `is_parsed` | §7 |
| 1.4.3 | If no order ID on a page, flag for manual review (`extracted_order_id` null, still `is_parsed=true`) | §3.2 |
| 1.4.4 | Parsing runs inside analyze flow (not on upload) for MVP simplicity | §10 |

#### 1.5 Reconciliation (synchronous)
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 1.5.1 | `POST /api/requests/{id}/analyze` runs parse + compare in-request (blocking); returns when done | §3.3, §11 Ph1 |
| 1.5.2 | Compare Excel order ID set vs PDF-extracted set | §12 |
| 1.5.3 | Persist `reconciliation_results`: `missing_in_pdf`, `extra_in_pdf` with `pdf_page_id` for extras | §3.3, §7 |
| 1.5.4 | Set request status: `processing` during run, `completed` or `error` after | §3.1 |
| 1.5.5 | Re-running analysis clears previous results for that request and recomputes | implied |
| 1.5.6 | `GET /api/requests/{id}/results` returns paginated missing and extra lists | §8 |

#### 1.6 Export
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 1.6.1 | `GET /api/requests/{id}/export/missing` → CSV with order IDs and request metadata | §3.5 |
| 1.6.2 | `GET /api/requests/{id}/export/extra` → ZIP of single-page PDFs named `error_{OrderID}.pdf` via `pypdf` | §3.5, §12 |
| 1.6.3 | Generate extra page files under `requests/{id}/extra_pages/` on export or during analysis (choose one; document in code) | §12 |

#### 1.7 File download & listing APIs
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 1.7.1 | `GET /api/requests/{id}/orders` downloads original order file | §8 |
| 1.7.2 | `GET /api/requests/{id}/pdfs` lists PDF metadata | §8 |

#### 1.8 Frontend — file explorer (minimal)
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 1.8.1 | Dashboard: grid/list of requests (folder metaphor), status badge, date, View action | §9 |
| 1.8.2 | New Request flow: create request → upload order file → upload PDFs (drag-and-drop) | §3.6, §10 |
| 1.8.3 | Request detail: tree or sections — Order Data, Invoice PDFs, Analysis Results | §9 |
| 1.8.4 | Order Data: table preview (first 100 rows), download link | §9 |
| 1.8.5 | Invoice PDFs: list with name, size, date; download per file | §9 |
| 1.8.6 | Run Analysis button with loading state (sync wait) | §3.6 |
| 1.8.7 | Results: two tabs — Missing Order IDs, Extra PDF Pages (list with page ref; download via export) | §3.4 |
| 1.8.8 | Export buttons for missing CSV and extra ZIP | §3.5 |
| 1.8.9 | Delete request with confirmation dialog | §9 |

#### 1.9 Non-functional (MVP level)
- Input validation on uploads (type, size limits: PDF ≤ 50 MB, order file ≤ 10 MB per PRD §13).
- HTTPS in production deployment notes (local HTTP acceptable for dev).
- Basic audit: log upload, analyze, delete to application log (structured).

### Out of scope (Phase 1)
- User authentication and roles (single implicit admin).
- Background workers, job IDs, progress polling.
- S3 production storage (local disk only).
- PDF thumbnails, inline preview, manual ID correction.
- Combined extra-pages PDF export, Excel export for missing IDs.
- Email/webhook notifications.
- Chunked uploads.

### Exit criteria
- [ ] User can complete full workflow in UI without API tools: new request → uploads → analyze → view missing/extra → export both files.
- [ ] Sample test data (1 CSV + 3 PDFs) reconciles correctly per PRD logic.
- [ ] Delete removes all DB records and files for the request.
- [ ] Invalid order file (no order ID column) returns actionable error.
- [ ] Analysis of ~100 PDF pages completes in acceptable time for demo (< 2 min target from PRD §14).

### Handoff to Phase 2
Phase 2 **wraps** the Phase 1 analyze/parsing logic in async jobs; it must not rewrite reconciliation rules. APIs added in Phase 2 should remain backward-compatible or versioned (`analyze` returns `job_id` but sync fallback optional during migration).

---

## Phase 2: Asynchronous Processing, Scale & Auth

**Goal:** Move heavy work off the request thread, add progress visibility, enable multi-user access with roles, and switch to object storage for deployment.

**Depends on:** Phase 1 exit criteria met; reconciliation and parsing modules callable as library functions.

### Requirements

#### 2.1 Background processing
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 2.1.1 | Introduce worker queue: **Celery + Redis** (Python) or **Bull + Redis** (Node) | §6, §11 Ph2 |
| 2.1.2 | `POST /api/requests/{id}/analyze` enqueues job; responds immediately with `job_id` | §8, Appendix |
| 2.1.3 | Worker executes: PDF parse all files → reconcile → save results (same logic as Phase 1) | §10 |
| 2.1.4 | `GET /api/requests/{id}/analysis-status` returns progress: queued, parsing, reconciling, completed, failed, percent optional | §8 |
| 2.1.5 | Retries on transient PDF parse failures (configurable count); permanent failures set request `error` with message | §4 Reliability |
| 2.1.6 | Raw files retained for reprocessing | §4 |

#### 2.2 Notifications
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 2.2.1 | In-app notification when analysis completes (toast/banner; poll or SSE) | §3.6 |
| 2.2.2 | UI unsubscribes or stops polling when user navigates away (no leak) | — |

#### 2.3 Large file handling
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 2.3.1 | Stream or chunked upload for order files and PDFs approaching limits | §11 Ph2 |
| 2.3.2 | Order import remains efficient at 50k rows (bulk DB operations) | §3.2 |

#### 2.4 Object storage (S3)
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 2.4.1 | Production storage via S3 (`boto3` or AWS SDK); local disk remains for dev | §3.1, §12 |
| 2.4.2 | Migrate path layout unchanged; signed or backend-proxied downloads only | §4 Security |
| 2.4.3 | No public bucket access | §4 |

#### 2.5 Authentication & authorization
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 2.5.1 | `users` table: email, password_hash, role (`admin`, `analyst`, `viewer`) | §2, §7 |
| 2.5.2 | Session or JWT auth on all `/api/*` except health | §4 |
| 2.5.3 | **Admin:** full access including delete and user management (minimal: list users, assign role) | §2 |
| 2.5.4 | **Analyst:** upload, analyze, view, export; no delete | §2 |
| 2.5.5 | **Viewer:** read-only (list, view, download, export results) | §2 |
| 2.5.6 | `requests.created_by` populated; optional filter by owner for future multi-tenant | §7 |

#### 2.6 Frontend updates
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 2.6.1 | Login page; persist session; logout | §2 |
| 2.6.2 | Run Analysis shows progress bar / status from `analysis-status` | §3.6 |
| 2.6.3 | Notification on completion | §3.6 |
| 2.6.4 | Hide/disable actions based on role | §2 |

#### 2.7 Operations
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 2.7.1 | Docker images for API, worker, frontend; compose includes Redis | §4 Scalability |
| 2.7.2 | Environment-based config for S3, Redis, DB | §4 |

### Out of scope (Phase 2)
- PDF thumbnails and inline page preview.
- Manual correction of extracted order IDs.
- Comprehensive HTML/PDF reconciliation report.
- Audit log UI (logging to DB deferred to Phase 3).
- OCR, ERP integration, multi-tenant orgs.
- Email/webhook notifications (listed as future in PRD §15).

### Exit criteria
- [ ] Analyze returns immediately; UI shows progress until complete.
- [ ] 1000 PDF pages analyzed in < 2 minutes in worker environment (PRD §14).
- [ ] Three roles enforced on API (automated tests or checklist).
- [ ] S3 storage works in staging; local dev unchanged.
- [ ] Failed page parse retries; unrecoverable errors surface in request detail.

### Handoff to Phase 3
Phase 3 adds UX and reporting on top of stable async pipeline and auth. `pdf_pages` and `reconciliation_results` schemas must support manual overrides and audit entries without breaking existing queries.

---

## Phase 3: Enhanced UX & Reporting

**Goal:** Improve review workflow (previews, manual fixes), deliver stakeholder-ready reports, and full auditability.

**Depends on:** Phase 2 exit criteria met.

### Requirements

#### 3.1 PDF preview & explorer UX
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 3.1.1 | Thumbnail or first-page preview for each PDF in request detail | §11 Ph3, §9 |
| 3.1.2 | Extra pages: preview individual page (render or embedded PDF viewer) | §3.4, §9 |
| 3.1.3 | Download single extra page without full ZIP | §3.4 |
| 3.1.4 | Export extra as single combined PDF (in addition to ZIP) | §3.5 |

#### 3.2 Manual correction
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 3.2.1 | UI to edit `extracted_order_id` on a `pdf_pages` row (analyst/admin) | §11 Ph3 |
| 3.2.2 | `PATCH /api/requests/{id}/pages/{pageId}` with validation against order ID pattern | — |
| 3.2.3 | Mark page as manually reviewed; store `corrected_by`, `corrected_at` (schema extension) | — |
| 3.2.4 | Re-run analysis respects manual values or offers “reconcile only” without re-parse | — |

#### 3.3 Reporting
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 3.3.1 | Generate reconciliation report (HTML or PDF): summary counts, missing list, extra list, request metadata, timestamp | §11 Ph3 |
| 3.3.2 | `GET /api/requests/{id}/export/report` | — |
| 3.3.3 | Export missing IDs as Excel in addition to CSV | §3.5 |

#### 3.4 Audit & analytics
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 3.4.1 | `audit_logs` table: user, action, resource_type, resource_id, timestamp, metadata JSON | §4 Auditability |
| 3.4.2 | Log: upload, delete, analyze start/complete, export, manual correction, login | §4 |
| 3.4.3 | Admin dashboard: recent activity, counts (requests, analyses, mismatches over time) | §11 Ph3 |

#### 3.5 UI polish
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 3.5.1 | Refine file-explorer tree (left panel / right content) per PRD §9 | §9 |
| 3.5.2 | Export Results dropdown (missing CSV/Excel, extra ZIP/PDF, full report) | §9 |
| 3.5.3 | Empty states, error states, and accessibility pass on primary flows | §3.6 |

#### 3.6 Non-functional (production hardening)
| ID | Requirement | PRD ref |
|----|-------------|---------|
| 3.6.1 | Rate limiting on upload and analyze endpoints | §4 Security |
| 3.6.2 | Document backup/restore for DB and S3 | §4 Reliability |
| 3.6.3 | Monitoring hooks (health + worker queue depth) | §4 Availability |

### Out of scope (Phase 3)
- OCR for scanned PDFs.
- ERP integrations.
- Multi-tenant organizations.
- Email/webhook notifications (future §15).

### Exit criteria
- [ ] Analyst can correct a misread order ID and re-run reconciliation with updated results.
- [ ] Extra pages viewable in browser; combined PDF export works.
- [ ] Report downloadable and suitable for finance handoff.
- [ ] Admin can view audit trail for a request.
- [ ] All Phase 1 and Phase 2 user stories still pass with auth enabled.

---

## Cross-Phase Dependencies

| Capability | Introduced | Extended in |
|------------|------------|-------------|
| DB schema | Phase 0 | 1: full columns; 2: users; 3: audit_logs, correction metadata |
| Storage abstraction | Phase 0 | 1: local; 2: S3 |
| Parse + reconcile logic | Phase 1 | 2: worker; 3: manual override |
| Analyze API | Phase 1 sync | 2: async + status |
| Export | Phase 1 CSV + ZIP | 3: Excel, combined PDF, report |
| UI explorer | Phase 1 minimal | 2: auth + progress; 3: tree + previews |
| Security | Phase 1 validation | 2: auth/roles; 3: rate limits, audit UI |

---

## Suggested Implementation Order (within each phase)

### Phase 1 — recommended sequence
1. Request CRUD + storage (1.1, 1.7 partial).
2. Order upload + import (1.2).
3. PDF upload + metadata (1.3).
4. Parsing + reconciliation services (1.4, 1.5) — unit test with PRD §12 samples.
5. Results + export APIs (1.5.6, 1.6).
6. Frontend dashboard and detail views (1.8).
7. Delete and error handling end-to-end.

### Phase 2 — recommended sequence
1. Extract parse/reconcile into callable service module (if not already).
2. Redis + worker wiring; async analyze (2.1).
3. analysis-status + frontend progress (2.1.4, 2.6.2).
4. S3 backend (2.4).
5. Auth + roles (2.5) then gate existing routes.
6. Notifications (2.2).
7. Chunked upload (2.3) if needed for limits.

### Phase 3 — recommended sequence
1. Audit log persistence (3.4.1–3.4.2) — instrument early in phase.
2. PDF previews (3.1).
3. Manual correction API + UI (3.2).
4. Report generation (3.3).
5. Admin analytics dashboard (3.4.3).
6. UI polish and extra export formats (3.1.4, 3.3.3, 3.5).

---

## Testing Expectations by Phase

| Phase | Minimum testing |
|-------|-----------------|
| 0 | Smoke: health check, migration up/down |
| 1 | Integration: full workflow; unit tests for regex parse and reconcile sets |
| 2 | Worker job tests; role-based API tests; load test ~1000 pages |
| 3 | E2E: manual correction flow; report snapshot; audit entries created |

---

## Risk Mitigation Between Phases

| Risk | Mitigation |
|------|------------|
| Phase 1 sync analyze blocks on large PDFs | Document size limits; prioritize Phase 2 if demos need large batches |
| Rewriting APIs in Phase 2 breaks frontend | Keep response shapes stable; add fields (`job_id`) rather than rename |
| Schema changes for manual correction | Add nullable columns in Phase 2 migration even if unused |
| S3 vs local path differences | Single storage interface from Phase 0; never branch paths in business logic |

---

## Definition of Done (project)

The PRD is fully addressed for v1.0 when:
- Phases 0–3 exit criteria are met.
- User stories §5 (1–6) are satisfied with Analyst and Admin roles.
- Success metrics §14 are measurable in staging (accuracy sample, performance benchmark, audit trail).

Future enhancements (OCR, ERP, multi-tenant, email/webhooks) remain out of v1.0 scope per PRD §15.

---

## Standalone tools (post-MVP)

| Tool | Spec | Route |
|------|------|-------|
| PDF Sticker Grid Imposition | [sticker-grid-imposition.md](./specs/sticker-grid-imposition.md) | `/tools/sticker-grid` |

Independent of reconciliation phases; uses shared auth and API infrastructure.
