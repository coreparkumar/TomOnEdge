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
if not defined OLLAMA_MODEL set OLLAMA_MODEL=qwen2.5:7b
if not defined OLLAMA_URL set OLLAMA_URL=http://127.0.0.1:11434
if not defined BACKEND_URL set BACKEND_URL=http://127.0.0.1:8000

:: Clean port 8000 if already in use
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    taskkill /PID %%a /F >nul 2>nul
)

:: Create .venv if it does not exist
if not exist .venv python -m venv .venv

:: Lazy-check Python imports using .venv\Scripts\python.exe
call .venv\Scripts\python.exe -c "import fastapi, uvicorn, pydantic_settings, requests, httpx, dotenv" 2>nul
if errorlevel 1 (
    echo Upgrading pip and installing required packages...
    call .venv\Scripts\python.exe -m pip install --upgrade pip >nul 2>&1
    if exist requirements.txt (
        call .venv\Scripts\python.exe -m pip install -r requirements.txt >nul 2>&1
    ) else (
        call .venv\Scripts\python.exe -m pip install fastapi uvicorn pydantic-settings requests httpx python-dotenv >nul 2>&1
    )
)

:: Start FastAPI on http://127.0.0.1:8000
call .venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000 --reload