@echo off
echo Starting AirMouse with RESPONSIVE configuration...
echo (Fast and precise control)
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Virtual environment not found! Please run setup.bat first.
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the application with responsive config
python src\main.py -c config_responsive.yaml

REM Deactivate when done
deactivate
