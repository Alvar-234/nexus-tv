<#
.SYNOPSIS
  Arranca el backend de NEXUS TV y abre el launcher en Edge en modo kiosco.
.PARAMETER Dev
  Usa el servidor de desarrollo de Vite (http://localhost:5173) en lugar del build.
#>
param([switch]$Dev)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Config = Get-Content (Join-Path $Root 'config\config.json') -Raw | ConvertFrom-Json
$Port = $Config.settings.server.port
$Edge = $Config.settings.edge.path
$LauncherProfile = $Config.settings.edge.launcher_user_data_dir
$PidFile = Join-Path $Root 'data\nexus.pids'

$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw "No existe .venv. Ejecuta: python -m venv .venv; .\.venv\Scripts\pip install -r backend\requirements.txt" }

function Test-Backend {
  try { Invoke-RestMethod "http://127.0.0.1:$Port/api/status" -TimeoutSec 2 | Out-Null; return $true } catch { return $false }
}

# Backend (si ya está en marcha, no se arranca otro)
$ids = @()
if (Test-Backend) {
  Write-Host 'El backend ya estaba en marcha.'
} else {
  $backend = Start-Process -FilePath $Python `
    -ArgumentList '-m', 'uvicorn', 'backend.app.main:app', '--host', $Config.settings.server.host, '--port', $Port `
    -WorkingDirectory $Root -WindowStyle Hidden -PassThru
  $ids += $backend.Id
}

# Launcher
if ($Dev) {
  $vite = Start-Process -FilePath 'npm.cmd' -ArgumentList 'run', 'dev' `
    -WorkingDirectory (Join-Path $Root 'frontend') -WindowStyle Minimized -PassThru
  $ids += $vite.Id
  $LauncherUrl = 'http://localhost:5173'
} else {
  $LauncherUrl = "http://localhost:$Port/"
}

# Esperar a que el backend responda
$deadline = (Get-Date).AddSeconds(20)
do {
  Start-Sleep -Milliseconds 500
  $ready = Test-Backend
} until ($ready -or (Get-Date) -gt $deadline)
if (-not $ready) { throw "El backend no respondió en 20 s. Revisa data\logs\backend.log" }

# Edge se cierra con stop.ps1 (WM_CLOSE); su PID no se guarda.
Start-Process -FilePath $Edge -ArgumentList '--kiosk', $LauncherUrl, '--edge-kiosk-type=fullscreen', "--user-data-dir=$LauncherProfile", '--no-first-run', '--no-default-browser-check' | Out-Null

if ($ids) { $ids | Add-Content $PidFile }
Write-Host "NEXUS TV iniciado (backend :$Port, launcher $LauncherUrl)"
