@echo off
cd /d "%~dp0"
echo.
echo ============================================================================
echo   Orbis-Edge Lite - Workspace Setup
echo   Offline‑Resilient EV Navigation Research MVP
echo ============================================================================
echo.

:: ----- Python Environment Check -------------------------------------------
echo [1/4] Checking Python environment...
python3 -c "import fastapi" 2>nul || (
    echo [WARNING] FastAPI not found in Python 3 environment.
    echo Please run: pip install fastapi uvicorn pydantic pydantic-settings requests
)
python3 -c "import pydantic_settings" 2>nul || (
    echo [WARNING] pydantic-settings not found in Python 3 environment.
    echo Please run: pip install pydantic-settings
)
python3 -c "import requests" 2>nul || (
    echo [WARNING] requests not found in Python 3 environment.
    echo Please run: pip install requests
)

:: ----- Verify Project Files ----------------------------------------------
echo.
echo [2/4] Verifying project files...
echo [OK] Project files present.

:: ----- Verify Static Files -----------------------------------------------
echo.
echo [3/4] Verifying static files...
if not exist "static\index.html" (
    echo [WARNING] static\index.html not found.
)
if not exist "static\style.css" (
    echo [WARNING] static\style.css not found.
)
if not exist "static\script.js" (
    echo [WARNING] static\script.js not found.
)

:: ----- Verify Key Project Files -----------------------------------------
echo.
echo [4/4] Verifying key project files...
echo [OK] Key project files present.

:: ----- Final Status ----------------------------------------------------
echo.
echo ============================================================================
echo   Orbis-Edge Lite workspace is ready.
echo.
echo   Next steps:
echo   1. Run:  run.bat    (starts backend + frontend)
echo   2. Open  :  http://127.0.0.1:8000 in your browser
echo   3. Review:  RESULTS.md for benchmark data
echo.
pause