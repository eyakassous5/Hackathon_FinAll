@echo off
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo Environnement Python introuvable : venv\Scripts\python.exe
    exit /b 1
)
where npm.cmd >nul 2>&1
if errorlevel 1 (
    echo npm.cmd est introuvable. Verifie l'installation de Node.js.
    exit /b 1
)
"%~dp0venv\Scripts\python.exe" -c "import socket,sys; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1); s.bind(('0.0.0.0',int(sys.argv[1])))" 8000 >nul 2>&1
if errorlevel 1 (
    echo Le port backend 8000 est occupe ou indisponible.
    exit /b 1
)
"%~dp0venv\Scripts\python.exe" -c "import socket,sys; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1); s.bind(('0.0.0.0',int(sys.argv[1])))" 5173 >nul 2>&1
if errorlevel 1 (
    echo Le port frontend 5173 est occupe ou indisponible.
    exit /b 1
)

start "RIZ9I Backend" /d "%~dp0." "%~dp0venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
start "RIZ9I Frontend" /d "%~dp0frontend" cmd /k npm.cmd run dev -- --host 127.0.0.1

echo Ouvre http://127.0.0.1:5173 une fois Vite pret.
echo Pour Voice, Ollama doit deja fonctionner avec le modele local configure.
