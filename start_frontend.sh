#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────
# Start the frontend dev server
# ──────────────────────────────────────────────────────────────
set -euo pipefail

cd "$(dirname "$0")/frontend"
exec npx next dev -p 3000
