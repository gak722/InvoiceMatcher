# Invoice Matcher Pro

A full-stack web application for reconciling invoice PDFs against order data (Excel/CSV). Upload order files and invoice PDFs, link them via a request ID, visually browse files, and run automated reconciliation.

## Prerequisites

- **Docker** & **Docker Compose** (for PostgreSQL)
- **Python** 3.11+
- **Node.js** 20+
- **npm** or **yarn**

## Quick start

### 1. Clone and configure

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local dev)
```

### 2. Start infrastructure

```bash
docker compose up -d
```

This starts PostgreSQL on port 5432. Redis (Phase 2) is available via `docker compose --profile phase2 up`.

### 3. Run database migrations

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
```

### 4. Start backend

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

Verify: `curl http://localhost:8000/api/health`

### 5. Start frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** — the dashboard should show a green "Connected" indicator.

## Project structure

```
InvoiceMatcher/
├── backend/           # Python FastAPI service
│   ├── app/
│   │   ├── api/       # Route handlers
│   │   ├── core/      # Config, logging, error handling
│   │   ├── db/        # Database session, health
│   │   ├── models/    # SQLAlchemy ORM models
│   │   └── storage/   # File storage abstraction
│   ├── alembic/       # Database migrations
│   └── tests/
├── frontend/          # Next.js 14+ app (App Router)
│   └── src/
│       ├── app/       # Pages and layout
│       ├── components/# Shared UI components
│       └── lib/       # API client, utilities
├── docs/              # PRD, phases, feature specs
├── data/storage/      # Local file storage (gitignored)
├── docker-compose.yml
├── .env.example
└── README.md
```

## Development commands

| Layer | Command | Description |
|-------|---------|-------------|
| Backend | `uvicorn app.main:app --reload --port 8000` | Dev server |
| Backend | `ruff check .` | Lint check |
| Backend | `ruff format .` | Auto-format |
| Backend | `alembic upgrade head` | Apply migrations |
| Frontend | `npm run dev` | Dev server |
| Frontend | `npm run lint` | Lint check |
| Frontend | `npm run format` | Auto-format |

## Environment variables

See [`.env.example`](.env.example) for all configurable variables.

## License

Proprietary — internal use.
