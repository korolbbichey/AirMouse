@echo off
REM Run AirMouse Enhanced with all new features

echo ================================================
echo AirMouse Enhanced - Full Feature Version
echo ================================================
echo.
echo New Features:
echo   - Right-click (Peace Sign gesture)
echo   - Middle-click (Three Finger gesture)
echo   - Drag and Drop (Hold Pinch)
echo   - Scroll (Move hand up/down)
echo   - Full logging and error handling
echo   - Camera auto-reconnection
echo   - Visual gesture feedback
echo.
echo ================================================

REM Activate virtual environment and run
call venv\Scripts\activate.bat
python src\main_enhanced.py -c config.yaml

REM Deactivate when done
call venv\Scripts\deactivate.bat
