# Phase 0 — Foundation (Overview)

| Field | Value |
|-------|-------|
| **Duration** | ~1 week |
| **Depends on** | — |
| **Blocks** | Phase 1 |

## Goal

Establish project structure, tooling, and empty shells so Phase 1 can focus on product features—not bootstrapping.

## Feature specs (implement in order)

1. [project-layout](./project-layout.md)
2. [backend-shell](./backend-shell.md)
3. [database](./database.md)
4. [storage](./storage.md)
5. [frontend-shell](./frontend-shell.md)
6. [devops](./devops.md)

## Out of scope

- File upload, parsing, analysis, export
- Authentication
- Background workers (Redis is placeholder only)

## Exit criteria

- [ ] `docker-compose up` starts PostgreSQL; backend connects and runs migrations
- [ ] Frontend loads and calls `GET /api/health` successfully
- [ ] Storage interface exists with local implementation
- [ ] All PRD core tables exist in schema (nullable columns OK)

## Handoff to Phase 1

Phase 1 assumes: working DB, storage abstraction, API skeleton, frontend shell. No feature APIs beyond health check.
