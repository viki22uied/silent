@echo off
REM Complete ML Monitoring System - Start All Services

echo.
echo ============================================
echo   ML MODEL MONITORING - Starting All Services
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
echo [1/3] Starting FastAPI Backend Server...
echo       Backend will run on: http://localhost:8001
echo       API docs at: http://localhost:8001/docs
echo.
start "FastAPI Backend" cmd /k "venv\Scripts\python.exe -m uvicorn backend.backend_api:app --host 0.0.0.0 --port 8001"

REM Wait for backend to start
timeout /t 3 /nobreak

REM Start Dashboard frontend
echo.
echo [2/3] Starting Dashboard Frontend Server...
echo       Dashboard will run on: http://localhost:8002
echo.
start "Dashboard Frontend" cmd /k "venv\Scripts\python.exe serve_dashboard.py"

REM Wait for frontend to start
timeout /t 2 /nobreak

REM Start Flask backend (optional - original Silent Killer)
echo.
echo [3/3] Starting Flask Backend (Optional)...
echo       Flask will run on: http://localhost:5003
echo.
start "Flask Backend" cmd /k "venv\Scripts\python.exe backend\app.py"

REM Wait a moment
timeout /t 2 /nobreak

echo.
echo ============================================
echo   ALL SERVERS STARTED
echo ============================================
echo.
echo Services running:
echo   - FastAPI Backend:   http://localhost:8001
echo   - API Documentation: http://localhost:8001/docs
echo   - Dashboard UI:      http://localhost:8002/dashboard.html
echo   - Flask Backend:     http://localhost:5003 (Optional)
echo.
echo Open your browser to: http://localhost:8002/dashboard.html
echo.
echo To stop servers: Close the command windows
echo.
pause

