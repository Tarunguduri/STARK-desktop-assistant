@echo off
title STARK Desktop Assistant

echo Starting STARK Desktop Assistant...

REM Change to script directory
cd /d "%~dp0"

REM Check if virtual environment exists
if exist "stark-env\Scripts\activate.bat" (
    echo Activating virtual environment...
    call stark-env\Scripts\activate.bat
)

REM Start STARK GUI
echo Launching STARK...
python "C:\Users\gudur\Desktop\STARK\stark_launcher.py"

if errorlevel 1 (
    echo.
    echo Error: STARK failed to start
    echo Press any key to exit...
    pause >nul
)