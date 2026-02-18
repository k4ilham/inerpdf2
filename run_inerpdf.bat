@echo off
title inerPdf Launcher
echo ===================================================
echo           inerPdf Automation Script (VENV)
echo ===================================================
echo.

:: 1. Cek dan Buat Virtual Environment
if not exist "venv" (
    echo [1/4] Creating virtual environment 'venv'...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b
    )
    echo Virtual environment created.
) else (
    echo [1/4] Virtual environment 'venv' already exists.
)

:: 2. Activate Venv
echo [2/4] Activating virtual environment...
call venv\Scripts\activate
if %errorlevel% neq 0 (
    echo [ERROR] Failed to activate virtual environment.
    pause
    exit /b
)

:: 3. Update Pip & Install Dependencies
echo [3/4] key update & Installing dependencies...
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b
)

:: 4. Cek Port & Run
echo.
echo ===================================================
echo [4/4] Starting inerPdf Application...
echo.

set found=0
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8080') do (
    echo Port 8080 is currently in use by PID %%a.
    echo Killing process %%a...
    taskkill /f /pid %%a >nul 2>&1
)

echo.
echo Access the app at: http://127.0.0.1:8080
echo.
python app.py

pause
