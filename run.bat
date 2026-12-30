@echo off
cd /d "%~dp0"
echo.
echo ============================================================================
echo   Orbis-Edge Lite - Run Script
echo   Offline‑Resilient EV Navigation Research MVP
echo ============================================================================
echo.

:: ----- Check Python environment --------------------------------------------
python3 -c "import fastapi" 2>nul || (
    echo.
    echo [ERROR] FastAPI not found in Python 3 environment.
    echo Please run: pip install fastapi uvicorn pydantic pydantic-settings requests
    pause
    exit /b 1
)

:: ----- Start Backend (FastAPI) -------------------------------------------
echo.
echo [Starting Backend (FastAPI + Uvicorn)]
cd /d "%~dp0"
start "Backend" cmd /k "python -m uvicorn app_minimal:app --host 127.0.0.1 --port 8000"
timeout /t 3 >nul
echo.

:: ----- Start Frontend ----------------------------------------------------
echo.
echo [Starting Frontend (Web UI)]
echo.
echo 1. Open http://127.0.0.1:8000 in your browser
echo 2. Use the mode toggle (OFFLINE_EDGE / ONLINE) to switch between states
echo 3. View route data, charger info, and vehicle state
echo.
echo [Opening frontend HTML file]
start "" "static\index.html"
timeout /t 2 >nul

:: ----- Final Status ------------------------------------------------------
echo.
echo ============================================================================
echo   Orbis-Edge Lite is now running.
echo   Backend:  http://127.0.0.1:8000
echo   Frontend: http://127.0.0.1:8000 (double‑click the static\index.html)
echo   Mode:     OFFLINE_EDGE (default)
echo   Press Ctrl+C in this window to stop the backend.
echo ============================================================================
echo.
pause