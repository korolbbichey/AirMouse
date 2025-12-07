@echo off
echo Starting AirMouse with NO CLICKS configuration...
echo (Cursor movement only - use physical mouse to click)
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Virtual environment not found! Please run setup.bat first.
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the application with no-clicks config
python src\main.py -c config_no_clicks.yaml

REM Deactivate when done
deactivate
