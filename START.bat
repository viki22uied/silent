@echo off
REM Silent Killer - Quick Start Script
REM This script starts both backend and frontend servers

echo.
echo ============================================
echo   SILENT KILLER - Starting All Services
echo ============================================
echo.

REM Check if venv exists
if not exist "venv" (
    echo ERROR: Virtual environment not found!
    echo Please run: python -m venv venv
    echo Then: venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

REM Start backend
echo.
echo [1/2] Starting Backend Server...
echo       Backend will run on: http://localhost:5000
echo.
start "Silent Killer Backend" cmd /k "venv\Scripts\python.exe backend\app.py"

REM Wait a moment for backend to start
timeout /t 2 /nobreak

REM Start frontend
echo.
echo [2/2] Starting Frontend Server...
echo       Dashboard will run on: http://localhost:8000
echo.
start "Silent Killer Frontend" cmd /k "venv\Scripts\python.exe serve.py"

REM Wait a moment for frontend to start
timeout /t 2 /nobreak

echo.
echo ============================================
echo   ✅ ALL SERVERS STARTED
echo ============================================
echo.
echo Open your browser to: http://localhost:8000
echo.
echo Servers running:
echo   - Backend API:   http://localhost:5000
echo   - Frontend UI:   http://localhost:8000
echo.
echo To stop servers: Close the command windows
echo.
pause
