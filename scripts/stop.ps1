<#
.SYNOPSIS
  Detiene NEXUS TV: cierra las ventanas de Edge con WM_CLOSE y luego el backend.
#>
$Root = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $Root 'data\nexus.pids'
$Python = Join-Path $Root '.venv\Scripts\python.exe'

# Primero Edge (launcher y apps), de forma ordenada.
if (Test-Path $Python) {
  & $Python (Join-Path $Root 'scripts\close_windows.py')
}

if (-not (Test-Path $PidFile)) {
  Write-Host 'El backend no parece estar en marcha.'
  return
}

foreach ($id in Get-Content $PidFile) {
  $proc = Get-Process -Id $id -ErrorAction SilentlyContinue
  if ($proc) {
    Write-Host "Deteniendo $($proc.ProcessName) ($id)"
    Stop-Process -Id $id -ErrorAction SilentlyContinue
  }
}
Remove-Item $PidFile
