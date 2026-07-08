@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo ============================================
  echo   第一次執行,正在建立 Python 環境與安裝套件
  echo   ^(約需 1-2 分鐘,只會跑這一次^)
  echo ============================================
  python -m venv .venv
  .venv\Scripts\python.exe -m pip install --upgrade pip
  .venv\Scripts\python.exe -m pip install -r requirements.txt
)

echo.
echo ============================================
echo   弧角天星七政四餘擇日系統 啟動中...
echo   請用瀏覽器開啟  http://127.0.0.1:5000
echo   結束請在此視窗按 Ctrl + C
echo ============================================
echo.

start "" http://127.0.0.1:5000
.venv\Scripts\python.exe backend\app.py

pause
