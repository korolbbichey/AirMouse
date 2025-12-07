@echo off
REM Run AirMouse Enhanced with stable configuration

echo ================================================
echo AirMouse Enhanced - Stable Configuration
echo ================================================
echo.
echo This version combines all enhanced features with
echo the stable config for maximum reliability.
echo.
echo ================================================

REM Activate virtual environment and run
call venv\Scripts\activate.bat
python src\main_enhanced.py -c config_stable.yaml

REM Deactivate when done
call venv\Scripts\deactivate.bat
