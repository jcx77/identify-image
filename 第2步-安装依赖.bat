@echo off
chcp 65001 >nul 2>&1
title 第2步 - 安装依赖

echo ============================================================
echo   第2步 - 安装依赖包
echo ============================================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先双击「第1步-安装Python.bat」
    echo.
    pause
    exit /b 1
)

python --version
echo.

set HF_ENDPOINT=https://hf-mirror.com

echo 正在安装 PyTorch（CPU 版本，约 200MB）...
echo 如果下载慢请耐心等待，不要关闭窗口。
echo.
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
if %errorlevel% neq 0 (
    echo.
    echo [失败] PyTorch 安装失败，请检查网络后重新双击此文件重试。
    echo.
    pause
    exit /b 1
)

echo.
echo 正在安装其他依赖...
echo.
pip install transformers pillow numpy faiss-cpu flask onnxruntime
if %errorlevel% neq 0 (
    echo.
    echo [失败] 依赖安装失败，请检查网络后重新双击此文件重试。
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   依赖安装完成!
echo   请双击「第3步-启动程序.bat」启动程序。
echo ============================================================
echo.
pause
