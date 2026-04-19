@echo off
chcp 65001 >nul 2>&1
title 本地图片搜索工具 - 一键安装

echo ============================================================
echo   本地图片搜索工具 - 一键安装向导
echo ============================================================
echo.
echo 本脚本将自动完成以下步骤：
echo   1. 检查并安装 Python 环境（如需要）
echo   2. 安装所有依赖包
echo   3. 选择图片文件夹并构建索引
echo   4. 启动搜索服务
echo.
echo 整个过程需要 5-15 分钟（取决于网络速度和图片数量）
echo.
pause

:: ============================================================
:: 步骤 1: 检查并安装 Python
:: ============================================================
echo.
echo [1/4] 检查 Python 环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo 未检测到 Python，尝试自动安装...
    echo.
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
    if %errorlevel% neq 0 (
        echo.
        echo [ERROR] 自动安装 Python 失败
        echo 请手动下载安装：https://www.python.org/downloads/
        echo 安装时务必勾选 "Add Python to PATH"
        pause
        exit /b 1
    )
    echo.
    echo Python 安装完成，正在刷新环境变量...
    :: 刷新 PATH 以识别新安装的 Python
    for /f "tokens=2*" %%A in ('reg query "HKCU\Environment" /v PATH 2^>nul') do set "USERPATH=%%B"
    for /f "tokens=2*" %%A in ('reg query "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" /v PATH 2^>nul') do set "SYSPATH=%%B"
    set "PATH=%SYSPATH%;%USERPATH%"
    python --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo.
        echo [提示] Python 已安装，但需要重启命令窗口才能生效
        echo 请关闭此窗口后重新双击 setup.bat
        pause
        exit /b 0
    )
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
    echo ============================================================
    echo [ERROR] 未选择文件夹，无法继续
    echo ============================================================
    echo.
    echo 首次使用必须选择图片文件夹来构建索引
    echo 请重新运行 setup.bat 并选择文件夹
    echo.
    echo ============================================================
    cd /d "%~dp0"
    pause
    exit /b 1
)

echo.
echo 已选择文件夹: %dir%
echo.
echo 开始构建索引（这可能需要较长时间，请耐心等待）...
cd /d "%~dp0src"
python image_search.py build --dir "%dir%"

if %errorlevel% neq 0 (
    echo.
    echo ============================================================
    echo [ERROR] 索引构建失败
    echo ============================================================
    echo.
    echo 可能的原因：
    echo   1. 缺少 VC++ 运行库（提示 DLL 错误）
    echo      解决：双击文件夹里的 vc_redist.x64.exe 安装后重试
    echo.
    echo   2. 文件夹路径包含中文或特殊字符
    echo      解决：选择路径为纯英文的文件夹
    echo.
    echo   3. 文件夹中没有图片文件
    echo      解决：选择包含图片的文件夹
    echo.
    echo ============================================================
    cd /d "%~dp0"
    pause
    exit /b 1
)

cd /d "%~dp0"
echo.
echo 索引构建完成！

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

set HF_ENDPOINT=https://hf-mirror.com
cd /d "%~dp0src"
python start_web.py
if %errorlevel% neq 0 (
    echo.
    echo ============================================================
    echo [ERROR] 服务启动失败
    echo ============================================================
    echo.
    echo 可能的原因：
    echo   1. 缺少 VC++ 运行库（提示 DLL 错误）
    echo      解决：双击文件夹里的 vc_redist.x64.exe 安装
    echo.
    echo   2. 端口 5002 被占用
    echo      解决：关闭占用端口的程序后重试
    echo.
    echo   3. 未构建索引
    echo      解决：重新运行 setup.bat 并选择图片文件夹
    echo.
    echo ============================================================
    cd /d "%~dp0"
    pause
    exit /b 1
)
