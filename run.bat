@echo off
REM AU Vaani: one-click start on Windows. Needs Python 3.10+ on PATH.
cd /d "%~dp0"
if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv || goto :nopython
)
call .venv\Scripts\activate.bat
echo Installing requirements (first run only takes a minute)...
python -m pip install -q -r requirements.txt
if not exist data\customers.json python data\generate_synthetic.py
if not exist web\dist\index.html (
  echo Building the web UI (first run only, needs Node.js 22+ from https://nodejs.org)...
  pushd web && call npm ci && call npm run build && popd
)
echo.
echo  AU Vaani is starting:
echo    Home page        http://localhost:8000
echo    Audit dashboard  http://localhost:8000/dashboard
echo  Use Chrome or Edge for the microphone. Press Ctrl+C to stop.
echo.
start "" http://localhost:8000
python -m uvicorn backend.main:app --port 8000
goto :eof

:nopython
echo Python was not found. Install Python 3.10+ from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause
