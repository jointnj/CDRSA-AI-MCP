@echo off
setlocal
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo Run install.cmd first.
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -B "%~dp0configure.py" %*
exit /b %errorlevel%
