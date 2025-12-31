@echo off
REM FastAPI ML Monitoring Dashboard - Quick Start Script

echo.
echo ============================================
echo   FASTAPI ML MONITORING - Starting Server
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

REM Start FastAPI backend
echo.
echo Starting FastAPI Backend Server...
echo Backend will run on: http://localhost:8001
echo API docs at: http://localhost:8001/docs
echo.
start "FastAPI Backend" cmd /k "venv\Scripts\python.exe backend\backend_api.py"

REM Wait a moment for backend to start
timeout /t 3 /nobreak

echo.
echo ============================================
echo   SERVER STARTED
echo ============================================
echo.
echo FastAPI Backend: http://localhost:8001
echo API Documentation: http://localhost:8001/docs
echo.
echo To stop server: Close the command window
echo.
pause

