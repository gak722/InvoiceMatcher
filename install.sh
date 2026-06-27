#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────
# Invoice Matcher Pro — Interactive Installer
# ──────────────────────────────────────────────────────────────
# This script guides you through setting up the application on
# a fresh machine (Linux, macOS, or Windows via Git Bash/WSL).
# It will:
#   1. Ask for PostgreSQL connection details
#   2. Ask for an initial admin user
#   3. Create the .env configuration file
#   4. Create the Python virtual environment & install deps
#   5. Run database migrations
#   6. Seed the admin user
#   7. Install frontend dependencies
#   8. Print instructions for running the app
#
# Usage:
#   chmod +x install.sh && ./install.sh
# ──────────────────────────────────────────────────────────────
set -euo pipefail

# ── Colours ──────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

info()  { echo -e "${CYAN}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; }

# ── Detect OS ────────────────────────────────────────────────
OS="unknown"
case "$(uname -s)" in
  Linux*)  OS="linux" ;;
  Darwin*) OS="macos" ;;
  MINGW*|MSYS*|CYGWIN*) OS="windows" ;;
esac

info "Detected OS: ${OS}"

# ── Helper: prompt with default ──────────────────────────────
prompt() {
  local label="$1" default="$2" var_name="$3" input
  if [ -n "$default" ]; then
    read -r -p "$label [$default]: " input
    echo "${input:-$default}"
  else
    read -r -p "$label: " input
    echo "$input"
  fi
}

prompt_password() {
  local label="$1" default="$2" var_name="$3" input
  if [ -n "$default" ]; then
    read -r -s -p "$label [$default]: " input
    echo
    echo "${input:-$default}"
  else
    read -r -s -p "$label: " input
    echo
    echo "$input"
  fi
}

# ── Step 0: locate project root ──────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

info "Project root: $SCRIPT_DIR"

# ── Step 1: PostgreSQL configuration ─────────────────────────
echo ""
info "────────────────────────────────────────────────────────"
info " Step 1: Database Configuration"
info "────────────────────────────────────────────────────────"
echo ""

DB_HOST=$(prompt "  Database host" "localhost")
DB_PORT=$(prompt "  Database port" "5432")
DB_USER=$(prompt "  Database user" "invoicematcher")
DB_PASSWORD=$(prompt_password "  Database password" "invoicematcher")
DB_NAME=$(prompt "  Database name" "invoicematcher")

DATABASE_URL="postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}"

# Test connection
info "Testing database connection…"
if command -v psql &>/dev/null; then
  PGPASSWORD="$DB_PASSWORD" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "SELECT 1;" &>/dev/null && {
    ok "Database connection successful."
  } || {
    warn "Could not connect via psql (the database may not be ready yet)."
    warn "Please ensure PostgreSQL is running and the database exists."
    echo ""
    read -r -p "  Continue anyway? [Y/n] " skip_db
    if [[ "$skip_db" =~ ^[nN] ]]; then
      error "Installation aborted."
      exit 1
    fi
  }
else
  warn "psql not found — skipping connection test."
  warn "Make sure PostgreSQL is accessible at ${DATABASE_URL}"
fi

# ── Step 2: Admin user ───────────────────────────────────────
echo ""
info "────────────────────────────────────────────────────────"
info " Step 2: Admin User"
info "────────────────────────────────────────────────────────"
echo ""

ADMIN_EMAIL=$(prompt "  Admin email" "admin@example.com")
ADMIN_PASSWORD=$(prompt_password "  Admin password" "admin123")

# ── Step 3: Create .env ──────────────────────────────────────
echo ""
info "────────────────────────────────────────────────────────"
info " Step 3: Generate Configuration"
info "────────────────────────────────────────────────────────"
echo ""

info "Writing .env file…"

cat > backend/.env <<ENVEOF
# ── Database ──────────────────────────────────────────────
DATABASE_URL=${DATABASE_URL}

# ── Storage ───────────────────────────────────────────────
STORAGE_LOCAL_PATH=./data/storage

# ── API ───────────────────────────────────────────────────
API_PORT=8000
API_HOST=0.0.0.0
DEBUG=false

# ── Auth ──────────────────────────────────────────────────
JWT_SECRET=$(python3 -c "import secrets;print(secrets.token_urlsafe(48))")

# ── CORS ──────────────────────────────────────────────────
CORS_ORIGINS=http://localhost:3000
ENVEOF

ok "backend/.env created"

# Also create frontend .env.local
cat > frontend/.env.local <<ENVEOF
NEXT_PUBLIC_API_URL=http://localhost:8000
ENVEOF

ok "frontend/.env.local created"

# ── Step 4: Backend setup ────────────────────────────────────
echo ""
info "────────────────────────────────────────────────────────"
info " Step 4: Backend Setup"
info "────────────────────────────────────────────────────────"
echo ""

info "Creating Python virtual environment…"
cd backend

if [ -d ".venv" ]; then
  warn "Virtual environment already exists — skipping."
else
  if command -v python3 &>/dev/null; then
    python3 -m venv .venv
  elif command -v python &>/dev/null; then
    python -m venv .venv
  else
    error "Python 3 not found. Please install Python 3.11+ and re-run."
    exit 1
  fi
  ok "Virtual environment created."
fi

# Activate
source .venv/bin/activate

info "Installing backend dependencies…"
pip install -e ".[dev]" 2>&1 | tail -1
ok "Dependencies installed."

# Create storage directory
mkdir -p data/storage
ok "Storage directory created."

# ── Step 5: Database migrations ──────────────────────────────
echo ""
info "────────────────────────────────────────────────────────"
info " Step 5: Database Migrations"
info "────────────────────────────────────────────────────────"
echo ""

info "Running Alembic migrations…"
alembic upgrade head && {
  ok "Migrations complete."
} || {
  error "Migration failed. Check your database connection and settings in backend/.env"
  exit 1
}

# ── Step 6: Seed admin user ──────────────────────────────────
echo ""
info "────────────────────────────────────────────────────────"
info " Step 6: Seed Admin User"
info "────────────────────────────────────────────────────────"
echo ""

SEED_ADMIN_EMAIL="$ADMIN_EMAIL" SEED_ADMIN_PASSWORD="$ADMIN_PASSWORD" python3 scripts/seed_admin.py
ok "Admin user seeded"

cd "$SCRIPT_DIR"

# ── Step 7: Frontend setup ───────────────────────────────────
echo ""
info "────────────────────────────────────────────────────────"
info " Step 7: Frontend Setup"
info "────────────────────────────────────────────────────────"
echo ""

cd frontend

info "Installing frontend dependencies…"
npm install 2>&1 | tail -1
ok "Frontend dependencies installed."

cd "$SCRIPT_DIR"

# ── Step 8: Ensure start scripts are executable ───────────────
echo ""
info "────────────────────────────────────────────────────────"
info " Step 8: Start Scripts"
info "────────────────────────────────────────────────────────"
echo ""

chmod +x start_backend.sh start_frontend.sh 2>/dev/null || true
ok "Start scripts ready: start_backend.sh, start_frontend.sh"

# ── Summary ──────────────────────────────────────────────────
echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  Installation Complete!${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════${NC}"
echo ""
echo -e "  ${CYAN}Admin login:${NC}"
echo -e "    Email:    ${ADMIN_EMAIL}"
echo -e "    Password: ${ADMIN_PASSWORD}"
echo ""
echo -e "  ${CYAN}Start the application:${NC}"
echo ""
echo -e "  Terminal 1 — Backend API:"
echo -e "    ${YELLOW}./start_backend.sh${NC}"
echo ""
echo -e "  Terminal 2 — Frontend:"
echo -e "    ${YELLOW}./start_frontend.sh${NC}"
echo ""
echo -e "  Then open ${CYAN}http://localhost:3000${NC} in your browser."
echo ""
echo -e "  ${YELLOW}Tip:${NC} To stop, press Ctrl+C in each terminal."
echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════${NC}"
