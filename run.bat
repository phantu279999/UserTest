@echo off
cd /d "%~dp0"
if not exist ".venv\usertest-ready-v15" (
    call setup.bat
    if errorlevel 1 (
        echo Setup failed. Review the error above.
        pause
        exit /b 1
    )
)
.venv\Scripts\python start.py
if errorlevel 1 pause
