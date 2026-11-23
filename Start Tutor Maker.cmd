@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    echo The Python virtual environment is missing. Follow the one-time Windows setup in README.md.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -u "scripts\run_app.py" %*
set "TUTOR_EXIT=%ERRORLEVEL%"
if not "%TUTOR_EXIT%"=="0" pause
exit /b %TUTOR_EXIT%
