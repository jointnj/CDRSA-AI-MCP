@echo off
setlocal
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto deps
py -3.11 -m venv .venv
if errorlevel 1 python -m venv .venv
if errorlevel 1 goto fail
:deps
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -B configure.py %*
if errorlevel 1 goto fail
echo Ready. See configs for client profiles and CLIENTS.md for instructions.
pause
exit /b 0
:fail
echo Setup failed. Check Python 3.11 and pip connectivity.
pause
exit /b 1
