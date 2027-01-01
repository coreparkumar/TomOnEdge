@echo off
SETLOCAL EnableDelayedExpansion
cd /d "%~dp0"
title Orbis-Edge - Runner

echo ==========================================
echo           Orbis-Edge Runner
echo ==========================================
echo.

:: Defaults
set "OLLAMA_MODEL=qwen2.5:7b"
set "OLLAMA_URL=http://127.0.0.1:11434"
set "BACKEND_URL=http://127.0.0.1:8000"

:: Read optional overrides from .env
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        if /i "%%~a"=="OLLAMA_MODEL" set "OLLAMA_MODEL=%%~b"
        if /i "%%~a"=="OLLAMA_URL" set "OLLAMA_URL=%%~b"
        if /i "%%~a"=="BACKEND_URL" set "BACKEND_URL=%%~b"
    )
)

echo [*] Model   : !OLLAMA_MODEL!
echo [*] Ollama  : !OLLAMA_URL!
echo [*] Backend : !BACKEND_URL!
echo.

:: 1. Stop any loaded instance of the model to free VRAM
echo [*] Stopping Ollama model !OLLAMA_MODEL! (if loaded)...
ollama stop "!OLLAMA_MODEL!" >nul 2>nul

:: 2. Verify Ollama is installed
where ollama >nul 2>&1
if errorlevel 1 (
    echo [ERROR] ollama command not found in PATH. Please install Ollama first.
    pause
    exit /b 1
)

:: 3. Restart Ollama and wait until ready
echo [*] Restarting Ollama service...
taskkill /IM ollama.exe /F >nul 2>nul
timeout /t 2 /nobreak >nul
start "" ollama app

echo [*] Waiting for Ollama on !OLLAMA_URL!/api/tags ...
set /a ollama_retries=0
:ollama_check
if !ollama_retries! GEQ 45 (
    echo [ERROR] Ollama not responding after 45 retries in 90 seconds.
    pause
    exit /b 1
)

curl --output nul --silent --fail "!OLLAMA_URL!/api/tags"
if errorlevel 1 (
    set /a ollama_retries+=1
    timeout /t 2 /nobreak >nul
    goto ollama_check
)
echo [*] Ollama is ready.

:: 4. Ensure configured model is available
if exist "Modelfile" (
    echo [*] Creating/updating model from Modelfile...
    ollama create "!OLLAMA_MODEL!" -f .\Modelfile
    if errorlevel 1 (
        echo [ERROR] Failed to create model "!OLLAMA_MODEL!" from Modelfile.
        pause
        exit /b 1
    )
) else (
    echo [*] Checking model availability: !OLLAMA_MODEL! ...
    ollama list | findstr /i "!OLLAMA_MODEL!" >nul
    if errorlevel 1 (
        echo [*] Model !OLLAMA_MODEL! not found locally. Pulling...
        ollama pull "!OLLAMA_MODEL!"
        if errorlevel 1 (
            echo [ERROR] Failed to pull model "!OLLAMA_MODEL!".
            pause
            exit /b 1
        )
    ) else (
        echo [*] Model !OLLAMA_MODEL! is already available.
    )
)

:: 5. Clean up stale processes on port 8000 and Electron
echo [*] Cleaning port 8000 and stale Electron processes...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    taskkill /PID %%a /F >nul 2>nul
)
taskkill /IM electron.exe /F >nul 2>nul

:: 6. Ensure Python virtual environment exists
if not exist ".venv" (
    echo [*] Creating virtual environment...
    python -m venv .venv
)

:: 7. Start Backend in a new window
echo [*] Starting Backend...
start "Orbis-Edge Backend" cmd /k "backend.bat"

:: 8. Poll Backend until healthy
echo [*] Waiting for Backend on !BACKEND_URL!/health ...
set /a backend_retries=0
:backend_poll
if !backend_retries! GEQ 90 (
    echo [ERROR] Backend not responding after 90 retries.
    pause
    exit /b 1
)

curl --output nul --silent --fail "!BACKEND_URL!/health"
if errorlevel 1 (
    curl --output nul --silent --fail "!BACKEND_URL!/api/health"
    if errorlevel 1 (
        set /a backend_retries+=1
        timeout /t 2 /nobreak >nul
        goto backend_poll
    )
)
echo [*] Backend is ready.

:: 9. Start Frontend (Electron) in a new window
echo [*] Starting Frontend...
start "Orbis-Edge Frontend" cmd /k "frontend.bat"

echo.
echo ==========================================
echo   Orbis-Edge Started
echo   Admin Dashboard : !BACKEND_URL!/admin
echo   Swagger Docs    : !BACKEND_URL!/docs
echo ==========================================
ENDLOCAL