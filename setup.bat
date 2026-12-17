@echo off
cd /d "%~dp0"
python -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python -m pip install --upgrade pip
if errorlevel 1 exit /b 1
.venv\Scripts\python -m pip install --upgrade -r requirements-all.txt -r requirements-smart.txt
if errorlevel 1 exit /b 1
.venv\Scripts\python -m playwright install chromium
if errorlevel 1 exit /b 1
.venv\Scripts\python -m patchright install chromium
if errorlevel 1 exit /b 1
echo ready> .venv\usertest-ready-v15
echo Setup complete. Run: .venv\Scripts\python start.py
