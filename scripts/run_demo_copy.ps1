<#
.SYNOPSIS
  Starts the QA Assistant demo on a demo database that the backend seeds itself, bound to this computer only.

.DESCRIPTION
  - No database file is needed in the repository. The backend inserts the six demo bugs at startup because
    DEMO_SEED=1 is set, and it writes them to backend\demo_session.db (DATABASE_URL), never to a team database.
  - DEMO_MODE is cleared on purpose: it makes the API read-only (403 on every write except the AI preview),
    which would break Submit, Accept, Edit and status changes during the demo.
  - The backend listens on 127.0.0.1 only and the Vite dev server on localhost only. Nothing is exposed to the network.
    The API has no authentication, so do not change these bindings for a public demo.
  - -Fresh deletes the previous demo database first, so the next start seeds the six bugs again from scratch.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\run_demo_copy.ps1 -Fresh
  powershell -ExecutionPolicy Bypass -File scripts\run_demo_copy.ps1 -BackendPort 8020 -FrontendPort 5190
#>
param(
  [int]$BackendPort = 8000,
  [int]$FrontendPort = 5173,
  [switch]$Fresh   # delete the previous demo database and let the backend seed the six bugs again
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$demoDb = Join-Path $backend "demo_session.db"
$python = Join-Path $backend ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) { throw "backend\.venv not found. Create it first (see README_MVP.md)." }
foreach ($p in @($BackendPort, $FrontendPort)) {
  if (Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue) { throw "Port $p is already in use. Stop that server or pass another port." }
}

if ($Fresh -and (Test-Path $demoDb)) {
  Remove-Item $demoDb -Force
  Write-Host "Deleted the previous demo database; the six demo bugs will be seeded again."
}

$dbUrl = "sqlite:///" + ($demoDb -replace "\\", "/")
$be = Start-Process -PassThru -WindowStyle Minimized -WorkingDirectory $backend -FilePath "cmd.exe" `
  -ArgumentList "/c", "set DEMO_MODE=&& set DEMO_SEED=1&& set DATABASE_URL=$dbUrl&& `"$python`" -m uvicorn app.main:app --host 127.0.0.1 --port $BackendPort"
$fe = Start-Process -PassThru -WindowStyle Minimized -WorkingDirectory $frontend -FilePath "cmd.exe" `
  -ArgumentList "/c", "set API_TARGET=http://127.0.0.1:$BackendPort&& npx vite --host localhost --port $FrontendPort --strictPort"

Write-Host ""
Write-Host "Demo database: backend\demo_session.db (seeded with the six demo bugs at startup)"
Write-Host "Backend : http://127.0.0.1:$BackendPort/docs   (cmd PID $($be.Id))"
Write-Host "Frontend: http://localhost:$FrontendPort        (cmd PID $($fe.Id))"
Write-Host "Stop both: close the two minimized windows, or run:  taskkill /PID $($be.Id) /T /F; taskkill /PID $($fe.Id) /T /F"
