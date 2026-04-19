@echo off
chcp 65001 >nul 2>&1
title 安装依赖

echo ============================================================
echo   本地图片搜索工具 - 安装（仅首次需要）
echo ============================================================
echo.

set "PYTHON=%~dp0python\python.exe"

if not exist "%PYTHON%" (
    echo [错误] 未找到内置 Python，文件可能不完整。
    echo 请重新获取完整的安装包。
    echo.
    pause
    exit /b 1
)

echo 正在安装依赖，请稍候...
echo.

"%PYTHON%" -m pip install --no-index --find-links "%~dp0packages" torch torchvision transformers pillow numpy faiss-cpu flask onnxruntime open-clip-torch deep-translator
if %errorlevel% neq 0 (
    echo.
    echo [失败] 安装失败。可能原因：
    echo   - 缺少 VC++ 运行库：双击 vc_redist.x64.exe 安装后重试
    echo   - packages 文件夹不完整：请重新获取安装包
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   安装完成! 请双击「启动.bat」使用程序。
echo ============================================================
echo.
pause
