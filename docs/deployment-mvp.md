# MVP Deployment Guide

> **Phase 1** — Production deployment notes for the Invoice Matcher Pro MVP.

## Architecture

```
                        ┌──────────────┐
                        │   Frontend    │
                        │  Next.js 14   │
                        │   :3000       │
                        └──────┬───────┘
                               │ HTTP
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

## Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | — | PostgreSQL connection string (`postgresql+asyncpg://user:pass@host:5432/dbname`) |
| `STORAGE_LOCAL_PATH` | No | `./data` | Directory for file storage (order files, PDFs) |
| `CORS_ORIGINS` | No | `http://localhost:3000` | Comma-separated allowed CORS origins |
| `NEXT_PUBLIC_API_URL` | Yes (frontend) | `http://localhost:8000` | Backend API URL for the frontend client |

### Production values

```bash
# Backend
DATABASE_URL=postgresql+asyncpg://invoicematcher:secure_password@db.internal:5432/invoicematcher
STORAGE_LOCAL_PATH=/data/invoice-files
CORS_ORIGINS=https://app.example.com

# Frontend
NEXT_PUBLIC_API_URL=https://api.example.com
```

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
- **File storage**: The `STORAGE_LOCAL_PATH` directory must be backed up regularly. In Phase 2 this will be replaced with S3-compatible object storage.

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
{"event": "order.uploaded", "request_id": "...", "row_count": 1500, "file_name": "orders.csv", "timestamp": "..."}
```

In production, configure your log aggregator (e.g., systemd-journald, CloudWatch, DataDog) to collect stdout.

## Security checklist (MVP)

- [ ] CORS restricted to known frontend origin
- [ ] Database password not committed to repository (use env vars or secrets manager)
- [ ] File upload size limits enforced (10 MB orders, 50 MB PDFs)
- [ ] Filenames sanitised (path traversal protection)
- [ ] No public unauthenticated access to file storage directory
- [ ] All database queries use parameterized SQL (SQLAlchemy ORM)

## Performance

| Metric | Target | Notes |
|--------|--------|-------|
| 100 PDF pages analyze | < 2 minutes | Single-threaded synchronous; Phase 2 introduces background workers |
| 50k order rows import | < 60 seconds | Batch inserts of 500 rows |

## Upgrade path to Phase 2

- Parse and reconcile logic are pure functions/services — they can be wrapped in background workers without rewriting rules.
- File storage has an abstract backend — swap `LocalStorage` for `S3Storage` by changing `app.storage.backend`.
- Auth middleware can be added without changing existing route logic.
