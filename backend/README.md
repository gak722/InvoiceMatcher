# Invoice Matcher Pro — Backend

Python **FastAPI** service with async PostgreSQL (SQLAlchemy + Alembic).

## Stack

| Component | Choice |
|-----------|--------|
| Framework | FastAPI |
| Runtime | Uvicorn |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 (async) |
| Migrations | Alembic |
| Storage | Local disk (S3 stub for Phase 2) |

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check (DB connectivity) |

Phase 1 will add all reconciliation endpoints.
