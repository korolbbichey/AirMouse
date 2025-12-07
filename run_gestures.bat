@echo off
REM Run AirMouse Enhanced with gesture-optimized config

echo ================================================
echo AirMouse Enhanced - Gesture Testing Mode
echo ================================================
echo.
echo This config makes gestures easier to trigger
echo for learning and testing purposes.
echo.
echo Gestures to try:
echo   Peace Sign (2 fingers) = Right Click
echo   Three Fingers = Middle Click
echo   Quick Pinch = Left Click
echo   Hold Pinch = Drag
echo.
echo ================================================

REM Activate virtual environment and run
call venv\Scripts\activate.bat
python src\main_enhanced.py -c config_gestures.yaml

REM Deactivate when done
call venv\Scripts\deactivate.bat
