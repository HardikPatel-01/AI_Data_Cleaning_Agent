@echo off
title AI Data Cleaning Agent
cd /d "%~dp0"
echo ==========================================
echo       AI DATA CLEANING AGENT
echo ==========================================
where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Install Python and select "Add Python to PATH".
    pause
    exit /b 1
)
echo Installing required packages...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Package installation failed. Check your internet connection and Python installation.
    pause
    exit /b 1
)
echo Starting the application...
python -m streamlit run app.py
pause
