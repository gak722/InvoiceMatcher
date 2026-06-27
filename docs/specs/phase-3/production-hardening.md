# Spec: Production Hardening

| Field | Value |
|-------|-------|
| **Phase** | 3 |
| **Requirement IDs** | 3.6.1–3.6.3 |
| **Depends on** | Phase 2 [operations](../phase-2/operations.md) |
| **PRD ref** | §4 |

## Summary

Rate limiting, operational documentation for backup/restore, and monitoring hooks for production readiness.

## Functional requirements

### FR-3.6.1 Rate limiting

Apply per-IP or per-user limits:

| Endpoint group | Limit |
|----------------|-------|
| `POST /api/auth/login` | 10 / minute |
| `POST .../orders`, `POST .../pdfs` | 20 / hour / user |
| `POST .../analyze` | 10 / hour / user |

**Response 429:**
```json
{
  "error": {
    "code": "RATE_LIMITED",
    "message": "Too many requests. Retry after 60 seconds.",
    "retry_after": 60
  }
}
```

Implementation: Redis sliding window or middleware (slowapi, express-rate-limit + Redis store).

### FR-3.6.2 Backup & restore documentation

`docs/operations/backup-restore.md`:

**PostgreSQL:**
- Daily logical backup (`pg_dump`) command
- Restore procedure to staging
- RPO/RTO targets (document aspirational: RPO 24h)

**S3:**
- Versioning recommendation
- Cross-bucket backup optional

**What to backup:** DB + S3 bucket; Redis ephemeral (no backup required).

### FR-3.6.3 Monitoring

**Health endpoints:**

| Check | Endpoint / method |
|-------|-------------------|
| API liveness | `GET /api/health` |
| DB | included in health |
| Redis | `GET /api/health/ready` — ping Redis |
| Worker | queue depth metric |

**Metrics to expose (Prometheus format optional):**

- `http_requests_total`
- `analysis_jobs_completed_total`
- `analysis_job_duration_seconds`
- `worker_queue_depth`

**Alerting suggestions (document only):**

- Worker queue depth > 100 for 5 min
- API error rate > 5%
- Health check failing 3 consecutive probes

## Security checklist (document)

- [ ] HTTPS only in production
- [ ] Secrets in vault/env, rotated
- [ ] DB migrations run before deploy
- [ ] Dependency audit (`pip audit` / `npm audit`)

## Acceptance criteria

- [ ] Rate limit returns 429 on burst login attempts
- [ ] `backup-restore.md` exists and is actionable
- [ ] `/api/health/ready` fails when Redis down
- [ ] Queue depth visible via metric or admin debug endpoint

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | 11 login attempts in 1 min | 429 |
| T2 | Stop Redis | ready check fails |
| T3 | Follow backup doc on staging | Successful restore drill |

## Out of scope

- Full Prometheus/Grafana deployment
- Automated backup cron in repo (document commands only)
