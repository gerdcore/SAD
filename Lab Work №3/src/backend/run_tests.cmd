@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
if errorlevel 1 exit /b 1
set "TEST_DATABASE_URL="
.venv\Scripts\python.exe -m pytest -q
endlocal
