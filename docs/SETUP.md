# Setup Guide — Invoice Matcher Pro

This guide covers installing and running Invoice Matcher Pro on **Linux**, **macOS**, and **Windows**.

---

## Prerequisites

| Requirement     | Version    | Notes |
|-----------------|------------|-------|
| Python          | ≥ 3.11     | Tested with 3.11–3.13 |
| Node.js         | ≥ 20       | LTS recommended |
| npm             | ≥ 10       | Ships with Node.js |
| PostgreSQL      | ≥ 15       | 16 or 17 recommended |

### Installing PostgreSQL

**Linux (Debian/Ubuntu)**
```bash
sudo apt update
sudo apt install postgresql postgresql-client
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

**Linux (Fedora/RHEL)**
```bash
sudo dnf install postgresql-server postgresql-contrib
sudo postgresql-setup --initdb
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

**macOS (Homebrew)**
```bash
brew install postgresql@16
brew services start postgresql@16
```

**Windows**
1. Download the installer from https://www.postgresql.org/download/windows/
2. Run the installer — note the port (default 5432), user (default `postgres`), and password you set
3. PostgreSQL will run as a Windows service automatically

### Create the database

Connect to PostgreSQL and create the database and user:

```bash
# Linux / macOS
sudo -u postgres psql

# Windows (run in Command Prompt as Administrator)
psql -U postgres
```

Inside `psql`:
```sql
CREATE USER invoicematcher WITH PASSWORD 'invoicematcher';
CREATE DATABASE invoicematcher OWNER invoicematcher;
\q
```

---

## Installation

You have two installer options. Choose whichever works for your OS:

| OS | Installer | How to run |
|----|-----------|------------|
| **Linux / macOS** | `install.sh` | `chmod +x install.sh && ./install.sh` |
| **Windows** | `install.ps1` | `.\install.ps1` (right-click → "Run with PowerShell" or from terminal) |

Both installers do the same thing — they prompt for database credentials and admin details, then set up the full stack automatically.

### Option 1: Linux / macOS — `install.sh`

```bash
# Clone the repository
git clone <repo-url> InvoiceMatcher
cd InvoiceMatcher

# Run the installer
chmod +x install.sh
./install.sh
```

### Option 2: Windows — `install.ps1`

```powershell
# Clone the repository, then open PowerShell in the project folder
.\install.ps1
```

> **Note:** If you get a security error about script execution policy, run:
> ```powershell
> Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
> ```
> Then run `.\install.ps1` again. This only affects the current PowerShell window.

### What the installer does

1. Asks for PostgreSQL connection details (defaults work for a standard local setup)
2. Asks for an admin email and password for first login
3. Generates `backend\.env` with a random JWT secret
4. Generates `frontend\.env.local` with the API URL
5. Creates a Python virtual environment and installs backend dependencies
6. Runs Alembic database migrations
7. Seeds the admin user
8. Installs frontend npm dependencies
9. Prints startup instructions and admin credentials

### Option 2: Manual setup

#### 1. Clone and configure

```bash
git clone <repo-url> InvoiceMatcher
cd InvoiceMatcher
cp .env.example backend/.env
```

Edit `backend/.env`:
- Set `DATABASE_URL` to your PostgreSQL connection string
- Set `JWT_SECRET` to a random string (or leave the default for testing)

```bash
# Frontend env
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > frontend/.env.local
```

#### 2. Backend

```bash
cd backend

# Virtual environment
python3 -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows

# Install dependencies
pip install -e ".[dev]"

# Storage directory
mkdir -p data/storage

# Run migrations
alembic upgrade head

# Seed admin user
SEED_ADMIN_EMAIL=admin@example.com SEED_ADMIN_PASSWORD=admin123 python3 scripts/seed_admin.py

cd ..
```

#### 3. Frontend

```bash
cd frontend
npm install
cd ..
```

---

## Running the Application

### Development mode

Open **two terminal windows**.

**Terminal 1 — Backend API:**
```bash
cd backend
source .venv/bin/activate           # Linux/macOS
# .venv\Scripts\activate            # Windows
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`.  
Verify: `curl http://localhost:8000/api/health`

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

The UI will be available at `http://localhost:3000`.

### Using the start scripts (Linux/macOS)

```bash
./start_backend.sh    # Terminal 1
./start_frontend.sh   # Terminal 2
```

---

## First Login

1. Open `http://localhost:3000` in your browser
2. Click **Sign In** (top-right)
3. Enter the admin email and password you provided during installation
4. You will see the dashboard with any existing requests

---

## Windows-Specific Notes

### Quick install (PowerShell)

Open PowerShell in the project folder and run:

```powershell
.\install.ps1
```

If you see a security error:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\install.ps1
```

### If the installer isn't available (manual PowerShell)

Follow the **Manual setup** steps above. Key differences from Linux:

| Step | Linux/macOS | Windows (PowerShell) |
|------|-------------|----------------------|
| Activate venv | `source .venv/bin/activate` | `.venv\Scripts\Activate.ps1` |
| Python command | `python3` | `python` |
| Environment vars | `export VAR=value` | `$env:VAR = "value"` |
| Path separator | `/` | `\` |

Example PowerShell commands for backend:
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
mkdir data\storage 2>$null
alembic upgrade head
$env:SEED_ADMIN_EMAIL="admin@example.com"
$env:SEED_ADMIN_PASSWORD="admin123"
python scripts/seed_admin.py
```

### PostgreSQL on Windows

- PostgreSQL usually installs to `C:\Program Files\PostgreSQL\16\`
- The `psql` command may need to be run from the PostgreSQL `bin` directory or added to your PATH
- The service starts automatically; you can manage it via **Services** (`services.msc`) or:
  ```powershell
  net start postgresql-16
  net stop postgresql-16
  ```

### Running in production-like mode

Frontend can be built and served standalone:

```bash
cd frontend
npm run build
npm start   # Serves on http://localhost:3000
```

---

## Configuration Reference

### `backend/.env`

| Variable             | Default                                  | Description |
|----------------------|------------------------------------------|-------------|
| `DATABASE_URL`       | `postgresql://user:pass@localhost:5432/db` | PostgreSQL connection string |
| `STORAGE_LOCAL_PATH` | `./data/storage`                         | Directory for local file storage |
| `API_PORT`           | `8000`                                   | Backend HTTP port |
| `API_HOST`           | `0.0.0.0`                                | Bind address |
| `DEBUG`              | `false`                                  | Enable debug logging |
| `JWT_SECRET`         | (auto-generated)                         | Secret key for JWT tokens |
| `JWT_ALGORITHM`      | `HS256`                                  | JWT signing algorithm |
| `JWT_EXPIRE_MINUTES` | `1440` (24h)                             | Token expiry |
| `CORS_ORIGINS`       | `http://localhost:3000`                   | Comma-separated allowed origins |
| `WORKER_MAX_RETRIES` | `3`                                      | Max analysis retries |

### `frontend/.env.local`

| Variable               | Default                    | Description |
|------------------------|----------------------------|-------------|
| `NEXT_PUBLIC_API_URL`  | `http://localhost:8000`    | Backend API base URL |

---

## Troubleshooting

### Database connection refused

```bash
# Check PostgreSQL is running
sudo systemctl status postgresql          # Linux
brew services list | grep postgresql      # macOS
net start | findstr postgres              # Windows

# Verify credentials
psql -U invoicematcher -d invoicematcher -h localhost
```

### Alembic migration fails

```bash
cd backend
source .venv/bin/activate
# Check current state
alembic current
# View SQL of pending migrations
alembic upgrade head --sql
# Apply step by step
alembic upgrade +1
```

### Frontend shows blank page or API errors

1. Make sure the backend is running (`curl http://localhost:8000/api/health`)
2. Check `frontend/.env.local` — `NEXT_PUBLIC_API_URL` must match the backend URL
3. Clear the Next.js cache: `rm -rf frontend/.next`
4. Check browser console for CORS errors — adjust `CORS_ORIGINS` in `backend/.env`

### Port already in use

```bash
# Find what's using the port
sudo lsof -i :8000    # Linux/macOS
netstat -ano | findstr :8000    # Windows

# Kill the process
kill -9 <PID>         # Linux/macOS
taskkill /PID <PID> /F  # Windows
```
# One-time: allow script execution for this session
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned

# Run the installer
.\install.ps1