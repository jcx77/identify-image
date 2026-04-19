@echo off
chcp 65001 >nul 2>&1
title 本地图片搜索工具 - 一键安装

echo ============================================================
echo   本地图片搜索工具 - 一键安装向导
echo ============================================================
echo.
echo 本脚本将自动完成以下步骤：
echo   1. 检查 Python 环境
echo   2. 安装所有依赖包
echo   3. 选择图片文件夹并构建索引
echo   4. 启动搜索服务
echo.
echo 整个过程需要 5-15 分钟（取决于网络速度和图片数量）
echo.
pause

:: ============================================================
:: 步骤 1: 检查 Python
:: ============================================================
echo.
echo [1/4] 检查 Python 环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] 未检测到 Python！
    echo.
    echo 请先安装 Python 3.10 或更高版本：
    echo https://www.python.org/downloads/
    echo.
    echo 安装时务必勾选 "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

python --version
echo Python 环境正常！

:: ============================================================
:: 步骤 2: 安装依赖
:: ============================================================
echo.
echo [2/4] 安装依赖包（这可能需要几分钟）...
echo.

echo 正在安装 PyTorch (CPU 版本)...
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] PyTorch 安装失败，请检查网络连接后重试
    pause
    exit /b 1
)

echo.
echo 正在安装其他依赖...
pip install transformers pillow numpy faiss-cpu flask onnxruntime
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] 依赖安装失败，请检查网络连接后重试
    pause
    exit /b 1
)

echo.
echo 依赖安装完成！

:: ============================================================
:: 步骤 3: 构建索引
:: ============================================================
echo.
echo [3/4] 构建图片索引...
echo.
echo 请在弹出的窗口中选择你的图片文件夹
timeout /t 2 >nul

for /f "delims=" %%I in ('powershell -noprofile -sta -command "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object System.Windows.Forms.FolderBrowserDialog; $f.Description='选择图片文件夹'; if($f.ShowDialog() -eq 'OK'){$f.SelectedPath}"') do set dir=%%I

if "%dir%"=="" (
    echo.
    echo [WARN] 未选择文件夹，跳过索引构建
    echo 稍后可以双击 build.bat 手动构建
    goto :skip_build
)

echo.
echo 已选择文件夹: %dir%
echo.
echo 开始构建索引（这可能需要较长时间，请耐心等待）...
cd /d "%~dp0src"
python image_search.py build --dir "%dir%"

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] 索引构建失败
    echo 请检查文件夹路径是否正确，或稍后手动运行 build.bat
    cd /d "%~dp0"
    pause
    exit /b 1
)

cd /d "%~dp0"
echo.
echo 索引构建完成！

:skip_build

:: ============================================================
:: 步骤 4: 启动服务
:: ============================================================
echo.
echo [4/4] 启动搜索服务...
echo.
echo 浏览器将自动打开搜索页面
echo 如果没有自动打开，请手动访问: http://127.0.0.1:5002
echo.
echo 按 Ctrl+C 可以停止服务
echo.
timeout /t 3 >nul

set HF_ENDPOINT=https://hf-mirror.com
cd /d "%~dp0src"
start http://127.0.0.1:5002
python start_web.py
