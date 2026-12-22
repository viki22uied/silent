@echo off
if not exist "venv" (
    echo Please run these first:
    echo   python -m venv venv
    echo   venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)
start "Dashboard" cmd /k "venv\Scripts\python.exe backend\backend_api.py"
start "Demo" cmd /k "venv\Scripts\python.exe backend\app.py"
echo Dashboard: http://localhost:8001
echo Demo:      http://localhost:5003
pause
