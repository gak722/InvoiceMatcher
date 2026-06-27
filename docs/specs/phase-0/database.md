# Spec: Database Schema & Migrations

| Field | Value |
|-------|-------|
| **Phase** | 0 |
| **Requirement IDs** | 0.3 |
| **Depends on** | [project-layout](./project-layout.md) |
| **PRD ref** | §7 |

## Summary

Connect to PostgreSQL and create the initial schema via migrations. Tables match PRD §7; columns needed only in later phases may be nullable or omitted until their phase.

## Functional requirements

### FR-0.3.1 Migration tooling

- Python: Alembic
- Node: Prisma or Knex

Migrations are version-controlled and runnable via documented CLI (`alembic upgrade head`, `npx prisma migrate dev`, etc.).

### FR-0.3.2 Initial tables

#### `requests`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | Default `gen_random_uuid()` |
| `created_by` | UUID nullable | FK → `users` in Phase 2 |
| `name` | VARCHAR nullable | User-friendly label |
| `order_file_name` | VARCHAR nullable | Set in Phase 1 |
| `order_file_path` | VARCHAR nullable | Storage key |
| `status` | VARCHAR | `uploaded`, `processing`, `completed`, `error` |
| `error_message` | TEXT nullable | Phase 2+ |
| `created_at` | TIMESTAMPTZ | Default `now()` |
| `updated_at` | TIMESTAMPTZ | Default `now()` |

Index: `created_at DESC` for list queries.

#### `order_rows`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `request_id` | UUID FK → `requests` ON DELETE CASCADE | |
| `order_id` | VARCHAR | Indexed |
| `raw_data` | JSONB | Full row from file |
| `row_number` | INTEGER | 1-based |

Index: `(request_id)`, `(request_id, order_id)`.

#### `pdf_files`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `request_id` | UUID FK → `requests` ON DELETE CASCADE | |
| `file_name` | VARCHAR | Original filename |
| `file_path` | VARCHAR | Storage key |
| `page_count` | INTEGER nullable | Set on upload in Phase 1 |
| `created_at` | TIMESTAMPTZ | |

#### `pdf_pages`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `pdf_file_id` | UUID FK → `pdf_files` ON DELETE CASCADE | |
| `page_number` | INTEGER | 0-based per PRD §12 |
| `extracted_order_id` | VARCHAR nullable | |
| `is_parsed` | BOOLEAN | Default `false` |

Unique: `(pdf_file_id, page_number)`.

Optional nullable columns for Phase 3 (add in Phase 2 migration if preferred):

- `corrected_order_id`, `corrected_by`, `corrected_at`, `is_manually_reviewed`

#### `reconciliation_results`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `request_id` | UUID FK → `requests` ON DELETE CASCADE | |
| `order_id` | VARCHAR | |
| `mismatch_type` | VARCHAR | `missing_in_pdf`, `extra_in_pdf` |
| `pdf_page_id` | UUID nullable FK → `pdf_pages` | For extras only |
| `created_at` | TIMESTAMPTZ | |

Index: `(request_id, mismatch_type)`.

### FR-0.3.3 Connection pool

Backend uses a connection pool; pool size configurable via env (default 5).

## Acceptance criteria

- [ ] `migrate up` creates all five tables without error
- [ ] `migrate down` (or reset) is documented for dev
- [ ] Health check reports database connectivity
- [ ] CASCADE delete from `requests` removes child rows

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Run migration on empty DB | All tables exist |
| T2 | Insert request + order_row, delete request | Child rows removed |

## Out of scope

- `users` table (Phase 2)
- `audit_logs` table (Phase 3)
- Seed data
