<#
.SYNOPSIS
    Invoice Matcher Pro — Interactive Installer (PowerShell)
.DESCRIPTION
    Guides you through setting up the application on Windows.
    It will:
      1. Ask for PostgreSQL connection details
      2. Ask for an initial admin user
      3. Create the .env configuration file
      4. Create the Python virtual environment & install deps
      5. Run database migrations
      6. Seed the admin user
      7. Install frontend dependencies
      8. Print instructions for running the app
.EXAMPLE
    .\install.ps1
.NOTES
    Requires PowerShell 5.1+ (ships with Windows 10/11).
    Requires PostgreSQL, Python 3.11+, and Node.js 20+ to be installed.
#>

#Requires -Version 5.1

# ── Helpers ──────────────────────────────────────────────────
$Host.UI.RawUI.WindowTitle = "Invoice Matcher Pro — Installer"

function Write-Info($msg)  { Write-Host "[INFO]  $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "[OK]    $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "[WARN]  $msg" -ForegroundColor Yellow }
function Write-Error($msg){ Write-Host "[ERROR] $msg" -ForegroundColor Red }

function Prompt-Input($label, $default) {
    if ($default) {
        $input = Read-Host "$label [$default]"
        return $(if ([string]::IsNullOrEmpty($input)) { $default } else { $input })
    } else {
        return Read-Host "$label"
    }
}

function Prompt-Password($label, $default) {
    if ($default) {
        $secure = Read-Host "$label [$default]" -AsSecureString
        if ($secure -eq $null -or $secure.Length -eq 0) { return $default }
        $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        return [System.Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    } else {
        $secure = Read-Host "$label" -AsSecureString
        $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        return [System.Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    }
}

# ── Step 0: locate project root ──────────────────────────────
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir
Write-Info "Project root: $ScriptDir"

# ── Step 1: PostgreSQL configuration ─────────────────────────
""
Write-Info "────────────────────────────────────────────────────────"
Write-Info " Step 1: Database Configuration"
Write-Info "────────────────────────────────────────────────────────"
""

$DbHost   = Prompt-Input "  Database host" "localhost"
$DbPort   = Prompt-Input "  Database port" "5432"
$DbUser   = Prompt-Input "  Database user" "invoicematcher"
$DbPass   = Prompt-Password "  Database password" "invoicematcher"
$DbName   = Prompt-Input "  Database name" "invoicematcher"

$DatabaseUrl = "postgresql://${DbUser}:${DbPass}@${DbHost}:${DbPort}/${DbName}"

# Test connection (optional — psql may not be in PATH)
$psqlPath = Get-Command "psql" -ErrorAction SilentlyContinue
if ($psqlPath) {
    Write-Info "Testing database connection…"
    $env:PGPASSWORD = $DbPass
    $result = & psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -c "SELECT 1;" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Ok "Database connection successful."
    } else {
        Write-Warn "Could not connect via psql (the database may not be ready yet)."
        Write-Warn "Please ensure PostgreSQL is running and the database exists."
        $continue = Read-Host "  Continue anyway? [Y/n]"
        if ($continue -match '^[nN]') {
            Write-Error "Installation aborted."
            exit 1
        }
    }
} else {
    Write-Warn "psql not found in PATH — skipping connection test."
    Write-Warn "Make sure PostgreSQL is accessible at ${DatabaseUrl}"
}

# ── Step 2: Admin user ───────────────────────────────────────
""
Write-Info "────────────────────────────────────────────────────────"
Write-Info " Step 2: Admin User"
Write-Info "────────────────────────────────────────────────────────"
""

$AdminEmail    = Prompt-Input "  Admin email" "admin@example.com"
$AdminPassword = Prompt-Password "  Admin password" "admin123"

# ── Step 3: Create .env ──────────────────────────────────────
""
Write-Info "────────────────────────────────────────────────────────"
Write-Info " Step 3: Generate Configuration"
Write-Info "────────────────────────────────────────────────────────"
""

Write-Info "Writing .env file…"

# Generate a random JWT secret using Python (most reliable cross-platform)
$JwtSecret = if (Get-Command "python" -ErrorAction SilentlyContinue) {
    python -c "import secrets;print(secrets.token_urlsafe(48))"
} elseif (Get-Command "python3" -ErrorAction SilentlyContinue) {
    python3 -c "import secrets;print(secrets.token_urlsafe(48))"
} else {
    # Fallback: generate a simple random string in PowerShell
    $bytes = [byte[]]::new(48)
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    [Convert]::ToBase64String($bytes) -replace '[+/=]', 'x'
}

@"
# ── Database ──────────────────────────────────────────────
DATABASE_URL=${DatabaseUrl}

# ── Storage ───────────────────────────────────────────────
STORAGE_LOCAL_PATH=./data/storage

# ── API ───────────────────────────────────────────────────
API_PORT=8000
API_HOST=0.0.0.0
DEBUG=false

# ── Auth ──────────────────────────────────────────────────
JWT_SECRET=${JwtSecret}

# ── CORS ──────────────────────────────────────────────────
CORS_ORIGINS=http://localhost:3000
"@ | Out-File -FilePath "backend\.env" -Encoding utf8 -Force

Write-Ok "backend\.env created"

# Frontend .env.local
@"
NEXT_PUBLIC_API_URL=http://localhost:8000
"@ | Out-File -FilePath "frontend\.env.local" -Encoding utf8 -Force

Write-Ok "frontend\.env.local created"

# ── Step 4: Backend setup ────────────────────────────────────
""
Write-Info "────────────────────────────────────────────────────────"
Write-Info " Step 4: Backend Setup"
Write-Info "────────────────────────────────────────────────────────"
""

Set-Location "backend"

# Detect Python command
$PythonCmd = if (Get-Command "python" -ErrorAction SilentlyContinue) { "python" }
            elseif (Get-Command "python3" -ErrorAction SilentlyContinue) { "python3" }
            else {
                Write-Error "Python 3 not found. Please install Python 3.11+ from https://python.org and re-run."
                exit 1
            }
Write-Info "Using Python command: $PythonCmd"

Write-Info "Creating Python virtual environment…"
if (Test-Path ".venv") {
    Write-Warn "Virtual environment already exists — skipping."
} else {
    & $PythonCmd -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to create virtual environment."
        exit 1
    }
    Write-Ok "Virtual environment created."
}

# Activate
.\.venv\Scripts\Activate.ps1

Write-Info "Installing backend dependencies…"
pip install -e ".[dev]" 2>&1 | Select-Object -Last 1
if ($LASTEXITCODE -ne 0) {
    Write-Error "pip install failed."
    exit 1
}
Write-Ok "Dependencies installed."

# Create storage directory
New-Item -ItemType Directory -Path "data\storage" -Force | Out-Null
Write-Ok "Storage directory created."

# ── Step 5: Database migrations ──────────────────────────────
""
Write-Info "────────────────────────────────────────────────────────"
Write-Info " Step 5: Database Migrations"
Write-Info "────────────────────────────────────────────────────────"
""

Write-Info "Running Alembic migrations…"
alembic upgrade head
if ($LASTEXITCODE -eq 0) {
    Write-Ok "Migrations complete."
} else {
    Write-Error "Migration failed. Check your database connection and settings in backend\.env"
    exit 1
}

# ── Step 6: Seed admin user ──────────────────────────────────
""
Write-Info "────────────────────────────────────────────────────────"
Write-Info " Step 6: Seed Admin User"
Write-Info "────────────────────────────────────────────────────────"
""

$env:SEED_ADMIN_EMAIL = $AdminEmail
$env:SEED_ADMIN_PASSWORD = $AdminPassword
python scripts/seed_admin.py
Write-Ok "Admin user seeded"

Set-Location $ScriptDir

# ── Step 7: Frontend setup ───────────────────────────────────
""
Write-Info "────────────────────────────────────────────────────────"
Write-Info " Step 7: Frontend Setup"
Write-Info "────────────────────────────────────────────────────────"
""

Set-Location "frontend"

Write-Info "Installing frontend dependencies…"
npm install 2>&1 | Select-Object -Last 1
Write-Ok "Frontend dependencies installed."

Set-Location $ScriptDir

# ── Summary ──────────────────────────────────────────────────
""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Green
Write-Host "  Installation Complete!" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Green
""
Write-Host "  Admin login:" -ForegroundColor Cyan
Write-Host "    Email:    $AdminEmail"
Write-Host "    Password: $AdminPassword"
""
Write-Host "  Start the application (in two terminals):" -ForegroundColor Cyan
""
Write-Host "  Terminal 1 — Backend API:" -ForegroundColor Yellow
Write-Host "    cd backend"
Write-Host "    .venv\Scripts\Activate.ps1"
Write-Host "    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
""
Write-Host "  Terminal 2 — Frontend:" -ForegroundColor Yellow
Write-Host "    cd frontend"
Write-Host "    npm run dev"
""
Write-Host "  Then open http://localhost:3000 in your browser." -ForegroundColor Cyan
""
Write-Host "  Tip: To stop, press Ctrl+C in each terminal." -ForegroundColor Yellow
""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Green
