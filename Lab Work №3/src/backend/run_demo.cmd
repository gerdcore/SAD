@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
set "DATABASE_URL=sqlite+pysqlite:///./publisher.db"
.venv\Scripts\python.exe -m publisher.seed
if errorlevel 1 exit /b 1
echo Swagger UI: http://127.0.0.1:8000/docs
.venv\Scripts\python.exe -m uvicorn publisher.api:create_app --factory --host 127.0.0.1 --port 8000
endlocal
