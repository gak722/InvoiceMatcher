# Spec: DevOps (Minimal)

| Field | Value |
|-------|-------|
| **Phase** | 0 |
| **Requirement IDs** | 0.6 |
| **Depends on** | [project-layout](./project-layout.md), [database](./database.md) |
| **PRD ref** | §4, §6 |

## Summary

Provide Docker Compose for local PostgreSQL (and Redis placeholder), plus lint/format tooling for backend and frontend.

## Functional requirements

### FR-0.6.1 Docker Compose services

```yaml
services:
  postgres:
    image: postgres:16-alpine
    ports: ["5432:5432"]
    environment:
      POSTGRES_USER: invoicematcher
      POSTGRES_PASSWORD: invoicematcher
      POSTGRES_DB: invoicematcher
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
    profiles: ["phase2"]   # optional until Phase 2
```

- Default `docker-compose up` starts Postgres only
- Document `docker compose --profile phase2 up` for Redis

### FR-0.6.2 Lint and format

| Layer | Tools |
|-------|-------|
| Python backend | ruff (lint + format) or black + flake8 |
| Frontend | ESLint + Prettier |

Scripts in package manifests:

- `lint` — check only
- `format` — auto-fix

### FR-0.6.3 Git ignore

Ensure ignored: `data/storage/`, `.env`, build artifacts, IDE folders.

## Acceptance criteria

- [ ] `docker compose up -d postgres` → DB accepts connections on 5432
- [ ] `npm run lint` / `ruff check` pass on scaffold code
- [ ] README documents compose commands

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Fresh `docker compose up` | Postgres healthy |
| T2 | Run lint in CI-local | Exit 0 |

## Out of scope

- Production Kubernetes manifests
- CI pipeline YAML (optional nice-to-have)
- Backend/frontend Docker images (Phase 2)
