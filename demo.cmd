@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    echo Run python -m venv .venv and install requirements.txt first.
    pause
    exit /b 1
)
.venv\Scripts\python.exe main.py --demo
if errorlevel 1 pause
