@echo off
chcp 65001 >nul
title NEXUS TV
rem Doble clic para cerrar NEXUS TV: cierra Edge sin forzarlo y detiene el backend.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\stop.ps1"
ping -n 4 127.0.0.1 >nul
