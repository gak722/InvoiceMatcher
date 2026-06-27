# Spec: Operations & Deployment

| Field | Value |
|-------|-------|
| **Phase** | 2 |
| **Requirement IDs** | 2.7.1–2.7.2 |
| **Depends on** | All Phase 2 backend specs |
| **PRD ref** | §4, §6 |

## Summary

Containerize API, worker, and frontend; document environment-based configuration for staging/production.

## Docker images

| Service | Dockerfile | Port |
|---------|------------|------|
| `api` | `backend/Dockerfile` | 8000 |
| `worker` | same image, different CMD | — |
| `frontend` | `frontend/Dockerfile` | 3000 |
| `postgres` | compose official image | 5432 |
| `redis` | compose official image | 6379 |

### docker-compose.prod.yml (or profiles)

```yaml
services:
  api:
    build: ./backend
    environment:
      - DATABASE_URL
      - REDIS_URL
      - STORAGE_BACKEND=s3
      - AWS_*
  worker:
    build: ./backend
    command: celery -A app.worker worker -l info
    environment: [same as api]
  frontend:
    build: ./frontend
    environment:
      - NEXT_PUBLIC_API_URL
```

## Environment configuration

| Env | Required in prod |
|-----|------------------|
| `DATABASE_URL` | ✓ |
| `REDIS_URL` | ✓ |
| `SECRET_KEY` / `JWT_SECRET` | ✓ |
| `STORAGE_BACKEND` | `s3` |
| `AWS_*`, `S3_BUCKET` | ✓ |
| `CORS_ORIGINS` | frontend URL |

## Health checks

- API: `GET /api/health` — liveness
- Worker: Celery inspect ping or Redis heartbeat (document)

## Horizontal scaling notes

- API: stateless, scale replicas behind load balancer
- Worker: scale Celery workers independently
- Redis: single instance for MVP; cluster later

## Acceptance criteria

- [ ] `docker compose -f docker-compose.prod.yml up` runs full stack
- [ ] Worker processes jobs when API enqueues
- [ ] All secrets from env, not in images
- [ ] `docs/deployment.md` documents staging setup

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Compose up + E2E analyze | Job completes |
| T2 | Restart worker mid-queue | Job retries or fails cleanly |

## Out of scope

- Kubernetes manifests
- Terraform / IaC
