# Spec: Project Layout & Configuration

| Field | Value |
|-------|-------|
| **Phase** | 0 |
| **Requirement IDs** | 0.1 |
| **Depends on** | — |
| **PRD ref** | §6 |

## Summary

Define a monorepo layout with separated frontend and backend, shared environment configuration, and a README that enables a new developer to run the stack locally in under 15 minutes.

## User stories

- As a **developer**, I want a clear folder structure so I know where to add API routes vs UI components.
- As a **developer**, I want documented environment variables so I can configure DB and storage without reading source code.

## Functional requirements

### FR-0.1.1 Repository structure

```
InvoiceMatcher/
├── backend/           # API service
├── frontend/          # Next.js (or React) app
├── docs/              # PRD, phases, specs
├── docker-compose.yml
├── .env.example
└── README.md
```

- Backend and frontend are independently installable (`package.json` or `pyproject.toml` each).
- No business logic in repo root except orchestration (compose, scripts).

### FR-0.1.2 Environment configuration

`.env.example` must document at minimum:

| Variable | Purpose | Example |
|----------|---------|---------|
| `DATABASE_URL` | PostgreSQL connection | `postgresql://user:pass@localhost:5432/invoicematcher` |
| `STORAGE_BACKEND` | `local` or `s3` | `local` |
| `STORAGE_LOCAL_PATH` | Root path for local files | `./data/storage` |
| `API_PORT` | Backend listen port | `8000` |
| `NEXT_PUBLIC_API_URL` | Frontend → API base | `http://localhost:8000` |

Phase 2 variables (`REDIS_URL`, `AWS_*`) may appear as commented placeholders.

### FR-0.1.3 README

README sections required:

1. Prerequisites (Docker, Node/Python version)
2. Clone and copy `.env.example` → `.env`
3. Start infrastructure: `docker-compose up -d`
4. Run migrations
5. Start backend and frontend (separate terminals or compose profile)
6. Verify: open frontend, health check succeeds

## Acceptance criteria

- [ ] `backend/` and `frontend/` directories exist with own dependency manifests
- [ ] `.env.example` lists all Phase 0 variables with comments
- [ ] README steps verified on a clean clone
- [ ] `.gitignore` excludes `.env`, `data/`, `node_modules/`, `__pycache__/`, `.venv/`

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Fresh clone, follow README | Health check passes |
| T2 | Missing `DATABASE_URL` | Backend fails fast with clear error |

## Out of scope

- CI/CD pipelines
- Production deployment guides
