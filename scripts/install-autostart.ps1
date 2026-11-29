<#
.SYNOPSIS
  Registra una tarea del Programador de tareas que arranca NEXUS TV al iniciar sesión (v1.0).
.PARAMETER Remove
  Elimina la tarea.
#>
param([switch]$Remove)

$TaskName = 'NEXUS TV'
$Root = Split-Path -Parent $PSScriptRoot

if ($Remove) {
  Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
  Write-Host "Tarea '$TaskName' eliminada."
  return
}

$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Root\scripts\start.ps1`"" `
  -WorkingDirectory $Root
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
# Sin privilegios elevados: Windows no deja inyectar teclas en ventanas de administrador.
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit 0

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
Write-Host "Tarea '$TaskName' registrada: NEXUS TV arrancará al iniciar sesión."
