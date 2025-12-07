@echo off
echo Starting AirMouse with STABLE configuration...
echo (Maximum stability, no drift)
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Virtual environment not found! Please run setup.bat first.
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the application with stable config
python src\main.py -c config_stable.yaml

REM Deactivate when done
deactivate
