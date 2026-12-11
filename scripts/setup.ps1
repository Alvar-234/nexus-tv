<#
.SYNOPSIS
  Prepara NEXUS TV la primera vez y lo mantiene al día. Se puede ejecutar siempre:
  solo hace lo que falta.
  - Crea .venv e instala el backend (y lo reinstala si cambia requirements.txt).
  - Instala las dependencias del launcher si faltan.
  - Compila el launcher si no existe el build o si cambió su código.
#>
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Frontend = Join-Path $Root 'frontend'
$Venv = Join-Path $Root '.venv'
$Python = Join-Path $Venv 'Scripts\python.exe'

function Need($cmd, $hint) {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "Falta $cmd. $hint" }
}

# Backend (Python)
if (-not (Test-Path $Python)) {
  Need 'python' 'Instala Python 3.11 o posterior desde https://www.python.org/downloads/'
  Write-Host 'Creando el entorno de Python (.venv)...'
  python -m venv $Venv
}
$req = Join-Path $Root 'backend\requirements.txt'
$hashFile = Join-Path $Venv '.requirements.sha256'
$hash = (Get-FileHash $req -Algorithm SHA256).Hash
if (-not (Test-Path $hashFile) -or (Get-Content $hashFile) -ne $hash) {
  Write-Host 'Instalando las dependencias del backend...'
  & $Python -m pip install --disable-pip-version-check -q -r $req
  if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias del backend' }
  Set-Content $hashFile $hash
}

# Launcher (Vue)
$dist = Join-Path $Frontend 'dist\index.html'
if (-not (Test-Path (Join-Path $Frontend 'node_modules'))) {
  Need 'npm.cmd' 'Instala Node.js 20 o posterior desde https://nodejs.org/'
  Write-Host 'Instalando las dependencias del launcher...'
  Push-Location $Frontend; try { npm.cmd install --no-fund --no-audit; if ($LASTEXITCODE -ne 0) { throw 'npm install falló' } } finally { Pop-Location }
}
$built = if (Test-Path $dist) { (Get-Item $dist).LastWriteTime } else { [datetime]::MinValue }
$sources = @(Get-ChildItem (Join-Path $Frontend 'src') -Recurse -File) + @(Get-Item (Join-Path $Frontend 'index.html'), (Join-Path $Frontend 'package.json'))
$changed = $sources | Where-Object { $_.LastWriteTime -gt $built } | Select-Object -First 1
if ($changed) {
  Need 'npm.cmd' 'Instala Node.js 20 o posterior desde https://nodejs.org/'
  Write-Host 'Compilando el launcher...'
  Push-Location $Frontend; try { npm.cmd run build; if ($LASTEXITCODE -ne 0) { throw 'La compilación del launcher falló' } } finally { Pop-Location }
}
Write-Host 'NEXUS TV está listo.'
