#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────
# Start the backend API server (development mode with hot-reload)
# ──────────────────────────────────────────────────────────────
set -euo pipefail

cd "$(dirname "$0")/backend"

# Activate virtual environment
if [ -d ".venv" ]; then
  source .venv/bin/activate
elif [ -d "venv" ]; then
  source venv/bin/activate
fi

exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
