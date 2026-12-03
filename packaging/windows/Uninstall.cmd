@echo off
chcp 65001 >nul
echo 卸载 Presentation Director（你做的演示文稿会保留）
if not exist "%LOCALAPPDATA%\PresentationDirector\uninstall.ps1" (
    echo Presentation Director 未安装。
    pause
    exit /b 0
)
cd /d "%TEMP%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%LOCALAPPDATA%\PresentationDirector\uninstall.ps1"
echo.
pause
