@echo off
echo Setting up AirMouse virtual environment...
echo.

REM Create virtual environment if it doesn't exist
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
pip install --upgrade pip
pip install -r requirements.txt

echo.
echo Setup complete! Virtual environment is activated.
echo To run the application, use: python src\main.py
echo To deactivate the virtual environment later, type: deactivate
