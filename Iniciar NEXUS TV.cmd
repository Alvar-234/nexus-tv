@echo off
chcp 65001 >nul
title NEXUS TV
rem Doble clic para abrir NEXUS TV. La primera vez prepara todo (puede tardar unos minutos).
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\setup.ps1"
if errorlevel 1 goto error
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\start.ps1" %*
if errorlevel 1 goto error
exit /b 0
:error
echo.
echo No se pudo iniciar NEXUS TV. Revisa el mensaje de arriba.
pause
exit /b 1
