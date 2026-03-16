# Sinyal Bot Application Launcher for Windows PowerShell

Write-Host "Starting Sinyal Crypto Signal Bot..." -ForegroundColor Green
Write-Host ""

# Check if Python is installed
try {
    $pythonVersion = python --version 2>&1
    Write-Host "Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python is not installed or not in PATH" -ForegroundColor Red
    pause
    exit 1
}

# Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
python -m pip install -q -r requirements.txt

# Start the application
Write-Host ""
Write-Host "Starting server on http://127.0.0.1:8001" -ForegroundColor Cyan
Write-Host "Open your browser and navigate to the URL above" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload

Read-Host "Press Enter to exit"
