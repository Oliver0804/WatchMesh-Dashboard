@echo off
REM WatchMesh Dashboard - Windows one-click launcher
REM Runs run.ps1 with execution policy bypass so users don't need to configure anything.
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
if %errorlevel% neq 0 pause
