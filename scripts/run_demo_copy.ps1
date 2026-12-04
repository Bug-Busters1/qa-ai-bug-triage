<#
.SYNOPSIS
  Starts the QA Assistant demo on a COPY of backend\qa_triage.db, bound to this computer only.

.DESCRIPTION
  - Never writes to backend\qa_triage.db. It copies it to backend\demo_session.db and the backend uses the copy,
    so actions taken during the demo (accept, edit, new bugs) never change the six original demo bugs.
  - It also saves a timestamped backup of the original under backend\backups\ before starting.
  - The backend listens on 127.0.0.1 only and the Vite dev server on localhost only. Nothing is exposed to the network.
    The API has no authentication (risk R-01/R-02), so do not change these bindings for a public demo.
  - It never runs scripts\seed_demo.py.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\run_demo_copy.ps1
  powershell -ExecutionPolicy Bypass -File scripts\run_demo_copy.ps1 -BackendPort 8020 -FrontendPort 5190 -Fresh
#>
param(
  [int]$BackendPort = 8000,
  [int]$FrontendPort = 5173,
  [switch]$Fresh   # re-copy the original even if demo_session.db already exists
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$original = Join-Path $backend "qa_triage.db"
$copy = Join-Path $backend "demo_session.db"
$python = Join-Path $backend ".venv\Scripts\python.exe"

if (-not (Test-Path $original)) { throw "backend\qa_triage.db not found. Do not reseed it; restore it from backend\backups instead." }
if (-not (Test-Path $python)) { throw "backend\.venv not found. Create it first (see README_MVP.md)." }
foreach ($p in @($BackendPort, $FrontendPort)) {
  if (Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue) { throw "Port $p is already in use. Stop that server or pass another port." }
}

$backups = Join-Path $backend "backups"
New-Item -ItemType Directory -Force $backups | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
Copy-Item $original (Join-Path $backups "qa_triage.$stamp.db")
if ($Fresh -or -not (Test-Path $copy)) { Copy-Item $original $copy -Force }
Write-Host "Backup saved: backend\backups\qa_triage.$stamp.db"
Write-Host "Demo uses:    backend\demo_session.db (the original is not touched)"

$dbUrl = "sqlite:///" + ($copy -replace "\\", "/")
$be = Start-Process -PassThru -WindowStyle Minimized -WorkingDirectory $backend -FilePath "cmd.exe" `
  -ArgumentList "/c", "set DATABASE_URL=$dbUrl&& `"$python`" -m uvicorn app.main:app --host 127.0.0.1 --port $BackendPort"
$fe = Start-Process -PassThru -WindowStyle Minimized -WorkingDirectory $frontend -FilePath "cmd.exe" `
  -ArgumentList "/c", "set API_TARGET=http://127.0.0.1:$BackendPort&& npx vite --host localhost --port $FrontendPort --strictPort"

Write-Host ""
Write-Host "Backend : http://127.0.0.1:$BackendPort/docs   (cmd PID $($be.Id))"
Write-Host "Frontend: http://localhost:$FrontendPort        (cmd PID $($fe.Id))"
Write-Host "Stop both: close the two minimized windows, or run:  taskkill /PID $($be.Id) /T /F; taskkill /PID $($fe.Id) /T /F"
