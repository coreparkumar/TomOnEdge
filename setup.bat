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
if not exist "app_minimal.py" (
    echo [ERROR] app_minimal.py not found. Please ensure the project is fully scaffolded.
    pause
    exit /b 1
)
if not exist "._synthetic_fixture.py" (
    echo [ERROR] _synthetic_fixture.py not found.
    pause
    exit /b 1
)
if not exist "test_fixture.py" (
    echo [ERROR] test_fixture.py not found.
    pause
    exit /b 1
)
if not exist "tomtom_adapter.py" (
    echo [ERROR] tomtom_adapter.py not found.
    pause
    exit /b 1
)
if not exist ".env" (
    echo [WARNING] .env not found. Creating default .env...
    echo OLLAMA_URL=http://localhost:11434 > .env
    echo OLLAMA_BASE_URL=http://127.0.0.1:11434 >> .env
    echo OLLAMA_MODEL=fil-catalyst >> .env
    echo OLLAMA_TIMEOUT=2000 >> .env
    echo OLLAMA_TEMPERATURE=0.7 >> .env
    echo OLLAMA_TOP_P=0.9 >> .env
    echo APP_MODE=OFFLINE_EDGE >> .env
    echo BACKEND_URL=http://127.0.0.1:8000 >> .env
)

:: ----- Verify Static Files -----------------------------------------------
echo.
echo [3/4] Verifying static files...
if not exist "static\index.html" (
    echo [WARNING] static\index.html not found. UI will not be available.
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
for %%F in (AGENTS.md PRD.md StepbyStepGuidePrompts.md CATALOG.md _synthetic_fixture.py) do (
    if not exist "%%F" (
        echo [ERROR] %%F not found. Project scaffold incomplete.
        pause
        exit /b 1
    )
)

echo.
echo [OK] All essential project files are present.
echo.

:: ----- Final Setup Note --------------------------------------------------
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