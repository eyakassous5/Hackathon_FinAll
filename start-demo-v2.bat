@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0database\start_demo_v2.ps1" %*
exit /b %ERRORLEVEL%
