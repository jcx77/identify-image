@echo off
chcp 65001 >nul 2>&1
title 第1步 - 安装 Python

echo ============================================================
echo   第1步 - 安装 Python
echo ============================================================
echo.

python --version >nul 2>&1
if %errorlevel% equ 0 (
    python --version
    echo.
    echo Python 已安装，无需操作。
    echo 请双击「第2步-安装依赖.bat」继续。
    echo.
    pause
    exit /b 0
)

echo 未检测到 Python，正在自动安装 Python 3.12 ...
echo.
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
if %errorlevel% neq 0 (
    echo.
    echo [失败] 自动安装未成功。
    echo 请手动下载安装: https://www.python.org/downloads/
    echo 安装时务必勾选 "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   Python 安装完成!
echo   请关闭此窗口，然后双击「第2步-安装依赖.bat」
echo ============================================================
echo.
pause
