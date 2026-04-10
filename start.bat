@echo off
chcp 65001 >nul
title 弧角天星七政四餘擇日系統
echo.
echo  ========================================
echo   弧角天星七政四餘擇日系統
echo   Launching on http://localhost:5000
echo  ========================================
echo.
cd /d %~dp0
python backend/app.py
pause
