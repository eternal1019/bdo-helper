@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在安裝 PyInstaller（只需要第一次）...
py -m pip install --upgrade pyinstaller
if %errorlevel% neq 0 (
    echo 安裝失敗，請確認已安裝 Python 並勾選 "Add python.exe to PATH"。
    pause
    exit /b 1
)
echo 正在打包 BDOHelper.exe ...
py -m PyInstaller --noconsole --onefile --name BDOHelper --add-data "recipes.json;." --add-data "icon.ico;." --icon icon.ico main.py
if %errorlevel% neq 0 (
    echo 打包失敗。
    pause
    exit /b 1
)
echo.
echo 完成！成品在 dist\BDOHelper.exe
pause
