# AirMouse Launcher for PowerShell

Write-Host "Starting AirMouse..." -ForegroundColor Green
Write-Host ""

# Check if virtual environment exists
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "Virtual environment not found! Please run setup.bat first." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

# Run the application
Write-Host "Running AirMouse..." -ForegroundColor Cyan
python src\main.py

# Deactivate when done
deactivate
