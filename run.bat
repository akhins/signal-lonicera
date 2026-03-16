@echo off
REM Sinyal Bot Application Launcher for Windows

echo Starting Sinyal Crypto Signal Bot...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if requirements are installed
echo Installing dependencies...
python -m pip install -q -r requirements.txt

REM Start the application
echo.
echo Starting server on http://127.0.0.1:8001
echo Open your browser and navigate to the URL above
echo Press Ctrl+C to stop the server
echo.

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload

pause
