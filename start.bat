@echo off
cd /d "%~dp0"

where ffmpeg >nul 2>nul
if %errorlevel% neq 0 (
  echo [!] FFmpeg не найден в PATH. Установи его (например: winget install Gyan.FFmpeg) и перезапусти терминал.
  pause
  exit /b 1
)

if not exist ".venv" (
  echo [*] Создаю виртуальное окружение...
  python -m venv .venv
)

call .venv\Scripts\activate.bat
pip install -q -r requirements.txt

echo [*] Запускаю Kiri Beats на http://127.0.0.1:8000
start "" "http://127.0.0.1:8000"
uvicorn main:app --host 127.0.0.1 --port 8000 --reload