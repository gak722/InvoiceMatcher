# MVP Deployment Guide

> **Phase 2** — Production deployment notes for the Invoice Matcher Pro MVP.

## Architecture

```
                        ┌──────────────┐
                        │   Frontend    │
                        │  Next.js 14   │
                        │   :3000       │
                        └──────┬───────┘
                               │ HTTP (JWT auth)
                        ┌──────▼───────┐
                        │   Backend     │
                        │  FastAPI      │
                        │  Uvicorn      │
                        │   :8000       │
                        └──────┬───────┘
                               │ asyncpg
                        ┌──────▼───────┐
                        │  PostgreSQL   │
                        │    :5432      │
                        └──────────────┘
```

Files are stored on the local disk under a configurable data directory (`STORAGE_LOCAL_PATH`).  
Analysis runs asynchronously in a background thread.  
Authentication is handled via JWT tokens (no external auth provider or Redis required).

## Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | — | PostgreSQL connection string (`postgresql+asyncpg://user:pass@host:5432/dbname`) |
| `STORAGE_LOCAL_PATH` | No | `./data` | Directory for file storage (order files, PDFs) |
| `CORS_ORIGINS` | No | `http://localhost:3000` | Comma-separated allowed CORS origins |
| `JWT_SECRET` | No | `change-me-in-production-use-a-real-secret` | Secret key for signing JWT tokens |
| `JWT_ALGORITHM` | No | `HS256` | JWT signing algorithm |
| `JWT_EXPIRE_MINUTES` | No | `1440` (24 h) | JWT token expiry in minutes |
| `WORKER_MAX_RETRIES` | No | `3` | Max retries for background analysis jobs |
| `NEXT_PUBLIC_API_URL` | Yes (frontend) | `http://localhost:8000` | Backend API URL for the frontend client |

### Production values

```bash
# Backend
DATABASE_URL=postgresql+asyncpg://invoicematcher:secure_password@db.internal:5432/invoicematcher
STORAGE_LOCAL_PATH=/data/invoice-files
CORS_ORIGINS=https://app.example.com
JWT_SECRET=replace-with-a-strong-random-secret

# Frontend
NEXT_PUBLIC_API_URL=https://api.example.com
```

## Roles & access

| Role | Permissions |
|------|-------------|
| **admin** | Full access — create/edit/delete requests, manage users, view all data |
| **analyst** | Create and run analysis on requests |
| **viewer** | Read-only access — browse requests and view results |

### Seeding the first admin

```bash
cd backend
python scripts/seed_admin.py --email admin@example.com --password my-secure-password
```

Default credentials if no flags provided: `admin@example.com` / `admin123`  
**Change the password immediately in production.**

## HTTPS termination

The application does not handle TLS directly. Place a reverse proxy in front:

### Nginx example

```nginx
server {
    listen 443 ssl;
    server_name app.example.com;

    ssl_certificate /etc/letsencrypt/live/app.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/app.example.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 443 ssl;
    server_name api.example.com;

    ssl_certificate /etc/letsencrypt/live/api.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.example.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Data persistence

- **Database**: Use a managed PostgreSQL (RDS, Cloud SQL, etc.) or self-hosted with persistent volumes.
- **File storage**: The `STORAGE_LOCAL_PATH` directory must be backed up regularly. The platform uses purely local disk storage (cloud object storage is not supported).

## Running without Docker (dev)

See `backend/README.md` and `frontend/README.md` for local development setup.

## Running with Docker Compose

```bash
docker-compose up --build
```

This starts all three services (frontend, backend, postgres) and mounts a local volume for file persistence.

## Logging

The backend outputs structured JSON logs to stdout at INFO level. Example:

```json
{"event": "analysis.completed", "request_id": "...", "job_id": "...", "duration_ms": 45000, "timestamp": "..."}
```

In production, configure your log aggregator (e.g., systemd-journald, CloudWatch, DataDog) to collect stdout.

## Security checklist (MVP)

- [ ] CORS restricted to known frontend origin
- [ ] Database password not committed to repository (use env vars or secrets manager)
- [ ] File upload size limits enforced (10 MB orders, 50 MB PDFs)
- [ ] Filenames sanitised (path traversal protection)
- [ ] No public unauthenticated access to file storage directory
- [ ] All database queries use parameterized SQL (SQLAlchemy ORM)
- [ ] JWT secret is a strong random value, not the default
- [ ] Default admin password changed immediately after first login

## Performance

| Metric | Target | Notes |
|--------|--------|-------|
| 100 PDF pages analyze | < 2 minutes | Background worker with progress tracking |
| 50k order rows import | < 60 seconds | Batch inserts of 500 rows |

## Upgrade path

- The async worker runs in-process via threads. For higher throughput, extract to a separate process consuming from a job queue (e.g., RabbitMQ, Redis RQ).
- Role-based access control can be extended with per-resource permissions.
- File storage abstraction is available at `backend/app/storage/` if a future phase adds cloud storage.
