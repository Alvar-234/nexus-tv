<#
.SYNOPSIS
  Deja la red lista para el control remoto (W10 de la checklist). Requiere administrador.

  1. Marca como PRIVADA la red por la que sale la laptop (tu Wi-Fi de casa).
     En una red pública Windows bloquea todo lo que llega de otros dispositivos.
  2. Crea (o corrige) la regla de firewall "NEXUS TV": entrada TCP 8000, solo en
     redes privadas y solo desde la subred local.

  No toca las reglas que bloquean Python en redes públicas: siguen protegiéndote
  si conectas la laptop a una Wi-Fi pública (allí NEXUS TV no será accesible).

.EXAMPLE
  # En PowerShell como administrador, desde la carpeta nexus-tv:
  .\scripts\configure-network.ps1
#>
$ErrorActionPreference = 'Stop'
$identity = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $identity.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  Write-Host 'Este script necesita PowerShell como administrador (clic derecho > Ejecutar como administrador).' -ForegroundColor Yellow
  exit 1
}

$Root = Split-Path -Parent $PSScriptRoot
$Port = (Get-Content (Join-Path $Root 'config\config.json') -Raw | ConvertFrom-Json).settings.server.port

# 1. Red por la que sale la laptop (la de la ruta por defecto)
$route = Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Sort-Object RouteMetric | Select-Object -First 1
$netProfile = Get-NetConnectionProfile -InterfaceIndex $route.InterfaceIndex
Write-Host "Red actual: '$($netProfile.Name)' ($($netProfile.InterfaceAlias)), categoría $($netProfile.NetworkCategory)"
if ($netProfile.NetworkCategory -ne 'Private') {
  Set-NetConnectionProfile -InterfaceIndex $route.InterfaceIndex -NetworkCategory Private
  Write-Host "  -> marcada como Privada" -ForegroundColor Green
}

# 2. Regla de firewall
$rule = Get-NetFirewallRule -DisplayName 'NEXUS TV' -ErrorAction SilentlyContinue
if ($rule) { $rule | Remove-NetFirewallRule }
New-NetFirewallRule -DisplayName 'NEXUS TV' -Description 'Control remoto de NEXUS TV (solo red privada, subred local)' `
  -Direction Inbound -Protocol TCP -LocalPort $Port -Profile Private -RemoteAddress LocalSubnet -Action Allow | Out-Null
Write-Host "Regla 'NEXUS TV' creada: TCP $Port, solo red privada y subred local" -ForegroundColor Green

$ip = (Get-NetIPAddress -InterfaceIndex $route.InterfaceIndex -AddressFamily IPv4).IPAddress | Select-Object -First 1
Write-Host ""
Write-Host "Listo. Desde el celular (en la misma Wi-Fi) prueba: http://${ip}:$Port/remote/"
