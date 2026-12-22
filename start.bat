@echo off
rem Compress every PDF in input\ into output\ (Windows). First run creates a local Python environment.
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
    echo Setting up a local Python environment ^(first run only^)...
    py -3 -m venv venv || python -m venv venv || (echo Python 3.10 or newer is needed: https://www.python.org/downloads/ & pause & exit /b 1)
    venv\Scripts\python.exe -m pip install --quiet -r requirements.txt
)
venv\Scripts\python.exe compress.py %*
pause
