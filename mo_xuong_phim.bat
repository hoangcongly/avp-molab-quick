@echo off
rem Mo Xuong phim: may chu nho chi chay tren may nay (127.0.0.1), giu moi phim mot thu muc trong "films".
rem Dong cua so nay la tat.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Khong thay .venv\Scripts\python.exe trong thu muc du an.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" studio.py --open
pause
