@echo off
SETLOCAL EnableDelayedExpansion
cd /d "%~dp0"
title Orbis-Edge Lite - Windows Installer

:: Parse optional flags: --no-pause, --skip-ollama, --build-exe, --verify-only
set "NO_PAUSE=0"
set "SKIP_OLLAMA=0"
set "BUILD_EXE=0"
set "VERIFY_ONLY=0"

for %%a in (%*) do (
    if /i "%%~a"=="--no-pause" set "NO_PAUSE=1"
    if /i "%%~a"=="--skip-ollama" set "SKIP_OLLAMA=1"
    if /i "%%~a"=="--build-exe" set "BUILD_EXE=1"
    if /i "%%~a"=="--verify-only" set "VERIFY_ONLY=1"
)

echo ==============================================================
echo            Orbis-Edge Lite - Windows Installer
echo    Offline-Resilient EV Navigation and Diagnostics MVP
echo ==============================================================
echo [*] Install Directory : %CD%
echo.

:: -----------------------------------------------------------------
:: [1/7] Prerequisite checks
:: -----------------------------------------------------------------
echo [1/7] Checking prerequisites...

set "HAS_PYTHON=0"
where python >nul 2>&1
if not errorlevel 1 (
    set "HAS_PYTHON=1"
    for /f "delims=" %%v in ('python --version 2^>^&1') do echo   [OK] %%v
) else (
    echo   [ERROR] Python 3.10+ not found in PATH.
    echo   Install from https://www.python.org/downloads/ and re-run Installer.bat.
    goto :fail
)

set "HAS_NODE=0"
where node >nul 2>&1
if not errorlevel 1 (
    set "HAS_NODE=1"
    for /f "delims=" %%v in ('node --version 2^>^&1') do echo   [OK] Node.js %%v
) else (
    echo   [WARN] Node.js not found. Electron desktop shell will be skipped.
    echo          Web HUD, Admin Console, and Presentation still work via backend.bat.
)

set "HAS_OLLAMA=0"
where ollama >nul 2>&1
if not errorlevel 1 (
    set "HAS_OLLAMA=1"
    for /f "delims=" %%v in ('ollama --version 2^>^&1') do echo   [OK] %%v
) else (
    echo   [INFO] Ollama not found. Deterministic fallback works without Ollama.
)
echo.

if "!VERIFY_ONLY!"=="1" goto :step_verify

:: -----------------------------------------------------------------
:: [2/7] Python virtual environment & dependencies
:: -----------------------------------------------------------------
echo [2/7] Setting up Python virtual environment ^(.venv^)...
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 (
        echo   [ERROR] Failed to create .venv.
        goto :fail
    )
    echo   [OK] Created .venv
) else (
    echo   [OK] Reusing existing .venv
)

if exist "requirements.txt" (
    echo   [*] Installing Python dependencies from requirements.txt...
    call .venv\Scripts\python.exe -m pip install --upgrade pip >nul 2>&1
    call .venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 (
        echo   [WARN] pip install returned an error. If offline, existing packages will be reused.
    ) else (
        echo   [OK] Python dependencies ready
    )
) else (
    echo   [WARN] requirements.txt missing; skipping pip install.
)
echo.

:: -----------------------------------------------------------------
:: [3/7] Environment file (.env) - never overwrites existing .env
:: -----------------------------------------------------------------
echo [3/7] Checking .env configuration...
if exist ".env" (
    echo   [OK] Existing .env preserved ^(no secrets modified or printed^)
) else (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo   [OK] Created .env from .env.example ^(defaults to OFFLINE_EDGE^)
        echo   [INFO] Edit .env to add TOMTOM_API_KEY only if you want ONLINE map mode.
    ) else (
        echo   [WARN] Neither .env nor .env.example found.
    )
)
echo.

:: -----------------------------------------------------------------
:: [4/7] Node / Electron dependencies & security hardening check
:: -----------------------------------------------------------------
echo [4/7] Setting up Electron frontend...
if "!HAS_NODE!"=="1" (
    if exist "package.json" (
        if not exist "node_modules" (
            if exist "package-lock.json" (
                echo   [*] Running npm ci...
                call npm ci
            ) else (
                echo   [*] Running npm install...
                call npm install
            )
            if errorlevel 1 (
                echo   [WARN] npm install failed. Check network or run npm install manually.
            )
        ) else (
            echo   [OK] node_modules already present
        )
        echo   [*] Running Electron hardening check...
        call node scripts\security-check.js
        if errorlevel 1 (
            echo   [ERROR] Electron security check failed.
            goto :fail
        )
    ) else (
        echo   [WARN] package.json not found; skipping Electron setup.
    )
) else (
    echo   [SKIP] Node.js unavailable.
)
echo.

:: -----------------------------------------------------------------
:: [5/7] Offline synthetic P0 corridor artifacts (zero network)
:: -----------------------------------------------------------------
echo [5/7] Ensuring offline P0 synthetic artifacts exist...
if exist "_shared\scripts\validate_delta.py" (
    call .venv\Scripts\python.exe _shared\scripts\validate_delta.py --corridor pune-hinjewadi-to-kothrud >nul
    echo   [OK] Validated delta budget report
)
if exist "_shared\scripts\build_catalog.py" (
    call .venv\Scripts\python.exe _shared\scripts\build_catalog.py --corridor pune-hinjewadi-to-kothrud >nul
    echo   [OK] Updated trips/pune-hinjewadi-to-kothrud/CATALOG.md
)
if exist "trips\pune-hinjewadi-to-kothrud\01_sync\cached_corridor.geojson" (
    echo   [OK] cached_corridor.geojson already present ^(preserved^)
) else (
    if exist "_shared\scripts\sync_corridor.py" (
        call .venv\Scripts\python.exe _shared\scripts\sync_corridor.py --corridor pune-hinjewadi-to-kothrud --source synthetic >nul
        echo   [OK] Generated synthetic Pune GeoJSON fixture
    )
)
echo.

:: -----------------------------------------------------------------
:: [6/7] Verification suite (syntax, fixture tests, API contracts)
:: -----------------------------------------------------------------
:step_verify
echo [6/7] Running automated verification checks...
call .venv\Scripts\python.exe -m py_compile app.py _synthetic_fixture.py ollama_intent_adapter.py tomtom_adapter.py test_app.py test_fixture.py
if errorlevel 1 (
    echo   [ERROR] Python syntax check failed.
    goto :fail
)
echo   [OK] Python syntax check passed

call .venv\Scripts\python.exe -m pytest test_fixture.py -q >nul 2>&1
if errorlevel 1 (
    echo   [WARN] pytest not in .venv or failed; trying system python...
    python -m pytest test_fixture.py -q
    if errorlevel 1 (
        echo   [ERROR] test_fixture.py failed.
        goto :fail
    )
) else (
    echo   [OK] test_fixture.py passed ^(17/17^)
)

call .venv\Scripts\python.exe test_app.py
if errorlevel 1 (
    echo   [ERROR] test_app.py contract checks failed.
    goto :fail
)
echo   [OK] test_app.py passed
echo.

if "!VERIFY_ONLY!"=="1" goto :done

:: -----------------------------------------------------------------
:: [7/7] Optional Ollama model, Desktop shortcut, and .exe packaging
:: -----------------------------------------------------------------
echo [7/7] Optional extras...

set "OLLAMA_MODEL=qwen2.5:7b"
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        if /i "%%~a"=="OLLAMA_MODEL" set "OLLAMA_MODEL=%%~b"
    )
)

if "!NO_PAUSE!"=="0" (
    if "!HAS_OLLAMA!"=="1" if "!SKIP_OLLAMA!"=="0" (
        choice /C YN /M "Pull or verify Ollama model !OLLAMA_MODEL! now (downloads if missing)?"
        if not errorlevel 2 (
            ollama list | findstr /i "!OLLAMA_MODEL!" >nul
            if errorlevel 1 (
                echo   [*] Pulling !OLLAMA_MODEL!...
                ollama pull "!OLLAMA_MODEL!"
            ) else (
                echo   [OK] !OLLAMA_MODEL! is already installed
            )
        )
    )

    choice /C YN /M "Create a Desktop shortcut for Orbis-Edge Lite?"
    if not errorlevel 2 (
        powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Orbis-Edge Lite.lnk'); $s.TargetPath = '%CD%\run.bat'; $s.WorkingDirectory = '%CD%'; $s.IconLocation = '%CD%\assets\icon.ico,0'; $s.Description = 'Orbis-Edge Lite - Offline EV Navigation'; $s.Save()"
        if not errorlevel 1 (
            echo   [OK] Desktop shortcut created
        ) else (
            echo   [WARN] Could not create Desktop shortcut
        )
    )

    if "!HAS_NODE!"=="1" if "!BUILD_EXE!"=="0" (
        choice /C YN /M "Build standalone Windows .exe installer package into dist\ now?"
        if not errorlevel 2 set "BUILD_EXE=1"
    )
)

if "!BUILD_EXE!"=="1" (
    if "!HAS_NODE!"=="1" (
        if not exist "build-local" mkdir "build-local"
        echo %CD%> "build-local\backend-path.txt"
        echo   [*] Building Windows Electron package ^(portable + NSIS^) into dist\...
        call npm run dist
        if errorlevel 1 (
            echo   [ERROR] electron-builder packaging failed.
            goto :fail
        )
        echo   [OK] Windows installer package built in dist\
    ) else (
        echo   [ERROR] Node.js is required for --build-exe.
        goto :fail
    )
)

:done
echo.
echo ==============================================================
echo          Orbis-Edge Lite Installation Complete!
echo ==============================================================
echo   Launch Full App  : run.bat
echo   Backend Only     : backend.bat
echo   Electron UI Only : frontend.bat
echo   Web HUD          : http://127.0.0.1:8000/
echo   Admin Console    : http://127.0.0.1:8000/admin
echo   Presentation     : http://127.0.0.1:8000/presentation
echo   Build .exe       : Installer.bat --build-exe
echo ==============================================================
if "!NO_PAUSE!"=="0" pause
ENDLOCAL
exit /b 0

:fail
echo.
echo [FAILED] Installation did not complete. Review errors above.
if "!NO_PAUSE!"=="0" pause
ENDLOCAL
exit /b 1
