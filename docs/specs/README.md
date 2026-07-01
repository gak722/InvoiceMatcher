# Feature Specifications — Invoice Matcher Pro

Detailed feature specs for each development phase. Each file is self-contained and implementable without re-reading the full PRD.

**Sources:** [PRD](../prd.md) · [Development Phases](../development_phases.md)

## How to use these specs

1. Complete phases in order (0 → 1 → 2 → 3).
2. Read the phase `_overview.md` first for scope, dependencies, and exit criteria.
3. Implement feature files in the suggested order listed in each overview.
4. Mark acceptance criteria `[x]` in pull requests or project tracking when done.

## Spec index

### Phase 0 — Foundation
| Spec | Feature |
|------|---------|
| [_overview](./phase-0/_overview.md) | Goals, exit criteria, handoff |
| [project-layout](./phase-0/project-layout.md) | Repository structure, env, README |
| [backend-shell](./phase-0/backend-shell.md) | API skeleton, health, logging, errors |
| [database](./phase-0/database.md) | PostgreSQL schema, migrations |
| [storage](./phase-0/storage.md) | File storage abstraction (local + S3 stub) |
| [frontend-shell](./phase-0/frontend-shell.md) | Next.js shell, API client, layout |
| [devops](./phase-0/devops.md) | Docker Compose, lint/format |

### Phase 1 — MVP Core Reconciliation
| Spec | Feature |
|------|---------|
| [_overview](./phase-1/_overview.md) | Goals, exit criteria, implementation order |
| [request-lifecycle](./phase-1/request-lifecycle.md) | Create, list, detail, delete requests |
| [order-upload](./phase-1/order-upload.md) | Excel/CSV upload and import |
| [pdf-upload](./phase-1/pdf-upload.md) | Batch PDF upload and metadata |
| [pdf-parsing](./phase-1/pdf-parsing.md) | pdfplumber extraction (sync) |
| [reconciliation](./phase-1/reconciliation.md) | Analyze, compare sets, results API |
| [export](./phase-1/export.md) | Missing CSV, extra pages ZIP |
| [file-download](./phase-1/file-download.md) | Download order file, list PDFs |
| [frontend-explorer](./phase-1/frontend-explorer.md) | Dashboard, upload flow, results UI |
| [non-functional](./phase-1/non-functional.md) | Validation, logging, limits |

### Phase 2 — Async, Scale & Auth
| Spec | Feature |
|------|---------|
| [_overview](./phase-2/_overview.md) | Goals, exit criteria, implementation order |
| [background-processing](./phase-2/background-processing.md) | Celery/Bull workers, job status |
| [notifications](./phase-2/notifications.md) | In-app completion notifications |
| [large-files](./phase-2/large-files.md) | Chunked/streaming uploads |
| [s3-storage](./phase-2/s3-storage.md) | Production object storage |
| [auth](./phase-2/auth.md) | Users, roles, JWT/session |
| [frontend-updates](./phase-2/frontend-updates.md) | Login, progress, role-based UI |
| [operations](./phase-2/operations.md) | Docker images, env config |

### Standalone tools
| Spec | Feature |
|------|---------|
| [sticker-grid-imposition](./sticker-grid-imposition.md) | PDF sticker grid imposition for print-ready label sheets |

### Phase 3 — Enhanced UX & Reporting
| Spec | Feature |
|------|---------|
| [_overview](./phase-3/_overview.md) | Goals, exit criteria, implementation order |
| [pdf-preview](./phase-3/pdf-preview.md) | Thumbnails, inline page viewer |
| [manual-correction](./phase-3/manual-correction.md) | Edit extracted order IDs |
| [reporting](./phase-3/reporting.md) | HTML/PDF report, Excel export |
| [audit-analytics](./phase-3/audit-analytics.md) | Audit logs, admin dashboard |
| [ui-polish](./phase-3/ui-polish.md) | Explorer tree, export dropdown, a11y |
| [production-hardening](./phase-3/production-hardening.md) | Rate limits, monitoring, backups |

## Spec template

Every feature file follows this structure:

- **Metadata** — phase, requirement IDs, depends on, status
- **Summary** — what and why
- **User stories**
- **Functional requirements** — numbered, testable
- **API contract** — where applicable
- **Data model** — tables/columns touched
- **Acceptance criteria** — checklist
- **Test scenarios**
- **Out of scope**
