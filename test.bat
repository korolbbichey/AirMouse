@echo off
REM Quick test script to verify AirMouse installation

echo ================================================
echo AirMouse Test Suite
echo ================================================
echo.
echo This will test:
echo   - Dependencies installation
echo   - Camera access
echo   - Hand tracking functionality
echo   - Configuration files
echo.
echo ================================================

REM Activate virtual environment and run tests
call venv\Scripts\activate.bat
python test_airmouse.py

REM Deactivate when done
call venv\Scripts\deactivate.bat

echo.
pause
