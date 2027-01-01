@echo off
SETLOCAL EnableDelayedExpansion
cd /d "%~dp0"

:: Read optional OLLAMA_MODEL, OLLAMA_URL, and BACKEND_URL from .env
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        if /i "%%~a"=="OLLAMA_MODEL" set "OLLAMA_MODEL=%%~b"
        if /i "%%~a"=="OLLAMA_URL" set "OLLAMA_URL=%%~b"
        if /i "%%~a"=="BACKEND_URL" set "BACKEND_URL=%%~b"
    )
)

:: Defaults
if not defined OLLAMA_URL set OLLAMA_URL=http://127.0.0.1:11434
if not defined BACKEND_URL set BACKEND_URL=http://127.0.0.1:8000

:: Poll backend /health until ready (max 90 retries, 2-second intervals)
set retries=0
:backend_check
if %retries% GEQ 90 (
    echo ERROR: Backend not responding after 90 retries in 180 seconds.
    echo Please ensure backend.bat is running.
    exit /b 1
)

curl --output nul --silent --fail "%BACKEND_URL%/health" 2>nul
if errorlevel 1 (
    curl --output nul --silent --fail "%BACKEND_URL%/api/health" 2>nul
    if errorlevel 1 (
        set /a retries+=1
        timeout /t 2 /nobreak >nul
        goto backend_check
    )
)

echo Backend is ready.

:: Check if node_modules exists
if not exist node_modules (
    echo node_modules missing. Running npm install...
    call npm install
    if errorlevel 1 (
        echo npm install failed.
        exit /b 1
    )
)

:: Run security check
call npm run security-check
if errorlevel 1 (
    echo Security check failed. Aborting Electron launch.
    exit /b 1
)

:: Launch Electron
call npm start