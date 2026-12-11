<#
.SYNOPSIS
  Comprueba la checklist de Windows de la v0.1 (W1–W10, sección 8.1 de docs/architecture.md).
  Solo lee la configuración; no cambia nada. Devuelve el número de comprobaciones fallidas.
#>
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$results = New-Object System.Collections.Generic.List[object]
function Add-Check($id, $name, $state, $detail) {
  $results.Add([pscustomobject]@{ Id = $id; Ajuste = $name; Estado = $state; Detalle = $detail })
}

# Lee el índice AC de un ajuste de energía (0x... en la primera línea de valor; funciona en cualquier idioma).
function Get-PowerAc($sub, $setting) {
  $out = powercfg /query SCHEME_CURRENT $sub $setting 2>$null
  $hex = $out | Select-String -Pattern '0x[0-9a-fA-F]{8}\s*$' | Select-Object -Last 2 | Select-Object -First 1
  if ($hex) { return [Convert]::ToInt32(($hex.Line -split '\s+')[-1], 16) }
  return $null
}

# W1 Inicio automático
$task = Get-ScheduledTask -TaskName 'NEXUS TV' -ErrorAction SilentlyContinue
if ($task) { Add-Check 'W1' 'Inicio automático' 'OK' "Tarea '$($task.TaskName)' ($($task.State))" }
else { Add-Check 'W1' 'Inicio automático' 'FALLA' 'Ejecuta scripts\install-autostart.ps1' }

Add-Check 'W2' 'Inicio de sesión sin bloqueo' 'MANUAL' 'Reinicia y cronometra hasta ver el launcher (< 60 s)'

# W3 Suspensión y pantalla (conectada)
$sleep = Get-PowerAc 'SUB_SLEEP' 'STANDBYIDLE'
$video = Get-PowerAc 'SUB_VIDEO' 'VIDEOIDLE'
if ($sleep -eq 0 -and $video -eq 0) { Add-Check 'W3' 'Suspensión y pantalla (conectada)' 'OK' 'Nunca' }
else { Add-Check 'W3' 'Suspensión y pantalla (conectada)' 'FALLA' "Suspensión: $sleep s, pantalla: $video s. Pon ambas en Nunca: powercfg /change standby-timeout-ac 0; powercfg /change monitor-timeout-ac 0" }

# W4 Tapa (conectada): 0 = No hacer nada
$lid = Get-PowerAc 'SUB_BUTTONS' 'LIDACTION'
if ($null -eq $lid) { Add-Check 'W4' 'Al cerrar la tapa (conectada)' 'REVISAR' 'Windows no expone este ajuste aquí; revisa Opciones de energía > Elegir el comportamiento del cierre de la tapa' }
elseif ($lid -eq 0) { Add-Check 'W4' 'Al cerrar la tapa (conectada)' 'OK' 'No hacer nada' }
else { Add-Check 'W4' 'Al cerrar la tapa (conectada)' 'FALLA' "Acción $lid. Panel de control > Opciones de energía > Elegir el comportamiento del cierre de la tapa" }

Add-Check 'W5' 'Solo segunda pantalla, 1920 × 1080' 'MANUAL' 'Win + P > Solo segunda pantalla'
Add-Check 'W6' 'Escalado y overscan' 'MANUAL' '150 % y "Just Scan"/1:1 en el televisor; los bordes del launcher se ven completos'

# W7 Salida de audio
if (Test-Path $Python) {
  $device = & $Python -c "from pycaw.pycaw import AudioUtilities; print(AudioUtilities.GetSpeakers().FriendlyName)" 2>$null
  if ($device -match 'HDMI|High Definition Audio|TV|Display') { Add-Check 'W7' 'Salida de audio' 'OK' $device }
  else { Add-Check 'W7' 'Salida de audio' 'REVISAR' "Predeterminada: $device. Con el televisor conectado, elige su salida HDMI" }
} else { Add-Check 'W7' 'Salida de audio' 'REVISAR' 'Falta .venv para leer el dispositivo' }

# W8 Notificaciones
$toasts = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Notifications\Settings' -Name 'NOC_GLOBAL_SETTING_TOASTS_ENABLED' -ErrorAction SilentlyContinue
if ($toasts -and $toasts.NOC_GLOBAL_SETTING_TOASTS_ENABLED -eq 0) { Add-Check 'W8' 'Notificaciones' 'OK' 'Desactivadas' }
else { Add-Check 'W8' 'Notificaciones' 'REVISAR' 'Configuración > Sistema > Notificaciones: activa No molestar o desactívalas' }

Add-Check 'W9' 'Windows Update' 'MANUAL' 'Horas activas que cubran el horario de uso'

# W10 Firewall y red: puerto 8000 solo en red privada, y la Wi-Fi de casa como privada
$route = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | Sort-Object RouteMetric | Select-Object -First 1
$net = if ($route) { Get-NetConnectionProfile -InterfaceIndex $route.InterfaceIndex -ErrorAction SilentlyContinue }
if ($net -and "$($net.NetworkCategory)" -eq 'Private') { Add-Check 'W10' 'Red privada' 'OK' "'$($net.Name)' es privada" }
elseif ($net) { Add-Check 'W10' 'Red privada' 'FALLA' "'$($net.Name)' es $($net.NetworkCategory): el celular no podrá conectarse. Ejecuta scripts\configure-network.ps1 como administrador" }
$rule = Get-NetFirewallRule -DisplayName 'NEXUS TV' -ErrorAction SilentlyContinue
if ($rule -and "$($rule.Profile)" -eq 'Private' -and "$($rule.Enabled)" -eq 'True') { Add-Check 'W10' 'Firewall' 'OK' 'Regla NEXUS TV, solo perfil privado' }
elseif ($rule) { Add-Check 'W10' 'Firewall' 'FALLA' "La regla existe con perfil $($rule.Profile); debe ser solo Private" }
else { Add-Check 'W10' 'Firewall' 'FALLA' 'Ejecuta scripts\configure-network.ps1 como administrador' }

$results | Format-Table -AutoSize -Wrap
$failed = @($results | Where-Object Estado -eq 'FALLA').Count
Write-Host "$failed comprobaciones fallidas; las MANUAL se revisan con el televisor conectado."
exit $failed
