@echo off
chcp 65001 >nul
cd /d "%~dp0"
where pyw >nul 2>nul
if %errorlevel%==0 (
    start "" pyw main.py
    exit /b 0
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw main.py
    exit /b 0
)
echo 找不到 Python。請先從 https://www.python.org/downloads/ 安裝 Python，
echo 安裝時記得勾選 "Add python.exe to PATH"，裝完再雙擊一次 run.bat。
pause
