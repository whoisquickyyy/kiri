@echo off
cd /d "%~dp0"

where python >nul 2>nul
if %errorlevel% neq 0 (
  echo [!] Python not found in PATH. Install Python 3.10+ with Add Python to PATH enabled.
  pause
  exit /b 1
)

where ffmpeg >nul 2>nul
if %errorlevel% neq 0 (
  echo [!] FFmpeg not found in PATH. Install it via winget install Gyan.FFmpeg and restart terminal.
  pause
  exit /b 1
)

if not exist ".venv" (
  echo [*] Creating virtual environment...
  python -m venv .venv
  if %errorlevel% neq 0 (
    echo [!] Failed to create .venv
    pause
    exit /b 1
  )
)

call .venv\Scripts\activate.bat
echo [*] Installing dependencies...
pip install -q -r requirements.txt
if %errorlevel% neq 0 (
  echo [!] Failed to install requirements.txt
  pause
  exit /b 1
)

echo [*] Starting Kiri Beats on http://127.0.0.1:8000
start "" "http://127.0.0.1:8000"
uvicorn main:app --host 127.0.0.1 --port 8000 --reload

echo.
echo [*] Server stopped.
pause