<#
.SYNOPSIS
  Detiene ordenadamente los procesos iniciados por start.ps1.
#>
$Root = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $Root 'data\nexus.pids'

if (-not (Test-Path $PidFile)) {
  Write-Host 'NEXUS TV no parece estar en marcha.'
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
