@echo off
setlocal enabledelayedexpansion
set "ROOT=%~dp0"
cd /d "%ROOT%"

set "NEED_VENV=0"
if not exist ".venv\Scripts\python.exe" (
    set "NEED_VENV=1"
) else (
    ".venv\Scripts\python.exe" -c "import sys" >nul 2>&1
    if errorlevel 1 (
        echo [INFO] Existing .venv is invalid for this machine. Recreating...
        rmdir /s /q ".venv"
        set "NEED_VENV=1"
    )
)

if "%NEED_VENV%"=="1" (
    echo [INFO] Creating Python virtual environment ^(.venv^)...
    set "SYS_PY="
    where python >nul 2>&1 && (
        python -c "import sys" >nul 2>&1 && set "SYS_PY=python"
    )
    if not defined SYS_PY (
        where py >nul 2>&1 && (
            py -3 -c "import sys" >nul 2>&1 && set "SYS_PY=py -3"
        )
    )
    if not defined SYS_PY (
        echo [ERROR] Python 3 not found on PATH. Install Python 3.11+ and retry.
        pause
        exit /b 1
    )

    !SYS_PY! -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        pause
        exit /b 1
    )

    echo [INFO] Installing backend requirements...
    ".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install backend\requirements.txt.
        pause
        exit /b 1
    )
)

if not exist "frontend\node_modules" (
    echo [INFO] Installing frontend dependencies...
    pushd "%ROOT%frontend"
    call npm install
    popd
)

echo Starting Backend (FastAPI on http://127.0.0.1:8000)...
start "YantraDrishti - Backend (8000)" cmd /k "cd /d "%ROOT%" && .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000"

echo Starting Frontend (Vite on http://localhost:5173)...
start "YantraDrishti - Frontend (5173)" cmd /k "cd /d "%ROOT%frontend" && npm run dev"

echo Waiting for backend health check before starting Demo stream...
powershell -NoProfile -Command "for ($i=0; $i -lt 30; $i++) { try { Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2 | Out-Null; exit 0 } catch { Start-Sleep -Seconds 1 } }; exit 1"

if errorlevel 1 (
    echo [WARNING] Backend did not respond within 30s. Check the Backend terminal for errors.
) else (
    echo Backend is ready! Starting Real-Time Scenario Injector...
    start "YantraDrishti - Sensor Stream" cmd /k "cd /d "%ROOT%" && .\.venv\Scripts\python.exe -m Demo.realtime_generator --interval 1"
)

echo Opening http://localhost:5173 in default browser...
start "" "http://localhost:5173"

echo All services launched. Close the 3 terminal windows to stop the app.
endlocal
