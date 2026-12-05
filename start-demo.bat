@echo off
REM Lance le backend (port 8000) et le frontend (port 5173) de RIZ9I, puis ouvre le navigateur.
REM Double-cliquer sur ce fichier depuis l'explorateur Windows.
REM Pour tout arreter : fermer les deux fenetres noires "RIZ9I Backend" et "RIZ9I Frontend".

cd /d "%~dp0"

echo Arret des anciens serveurs encore actifs (ports 8000 et 5173)...
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:":8000 .*LISTENING" /c:":5173 .*LISTENING"') do taskkill /PID %%p /F >nul 2>&1
timeout /t 2 /nobreak >nul

start "RIZ9I Backend" cmd /k "python -m uvicorn backend.main:app --reload"
start "RIZ9I Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo Demarrage en cours... le navigateur va s'ouvrir dans 10 secondes.
timeout /t 10 /nobreak >nul
start http://localhost:5173
