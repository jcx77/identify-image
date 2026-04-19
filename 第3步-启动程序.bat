@echo off
chcp 65001 >nul 2>&1
title 本地图片搜索工具

echo ============================================================
echo   本地图片搜索工具 - 启动
echo ============================================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先完成第1步和第2步。
    echo.
    pause
    exit /b 1
)

python -c "import flask" >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 依赖未安装，请先双击「第2步-安装依赖.bat」。
    echo.
    pause
    exit /b 1
)

set HF_ENDPOINT=https://hf-mirror.com

:: 检查索引是否已存在
if exist "%~dp0src\pkl\image_index.pkl" (
    echo 已有图片索引，直接启动服务...
    echo.
    goto start_server
)

:: 首次使用：选择文件夹并构建索引
echo 首次使用，请在弹出的窗口中选择你的图片文件夹。
echo.
timeout /t 2 >nul

for /f "delims=" %%I in ('powershell -noprofile -sta -command "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object System.Windows.Forms.FolderBrowserDialog; $f.Description='选择图片文件夹'; if($f.ShowDialog() -eq 'OK'){$f.SelectedPath}"') do set dir=%%I

if "%dir%"=="" (
    echo [错误] 未选择文件夹，无法继续。
    echo 请重新双击此文件并选择图片文件夹。
    echo.
    pause
    exit /b 1
)

echo 已选择: %dir%
echo.
echo 开始构建索引（可能需要较长时间，请耐心等待）...
echo.
cd /d "%~dp0src"
python image_search.py build --dir "%dir%"
if %errorlevel% neq 0 (
    echo.
    echo [失败] 索引构建失败。可能原因：
    echo   - 缺少 VC++ 运行库：双击 vc_redist.x64.exe 安装后重试
    echo   - 文件夹中没有图片
    echo.
    cd /d "%~dp0"
    pause
    exit /b 1
)
cd /d "%~dp0"
echo.
echo 索引构建完成!
echo.

:start_server
echo 正在启动搜索服务...
echo 浏览器将自动打开 http://127.0.0.1:5002
echo 按 Ctrl+C 可以停止服务
echo.
cd /d "%~dp0src"
python start_web.py
if %errorlevel% neq 0 (
    echo.
    echo [失败] 服务启动失败。可能原因：
    echo   - 缺少 VC++ 运行库：双击 vc_redist.x64.exe 安装
    echo   - 端口 5002 被占用
    echo.
    cd /d "%~dp0"
    pause
    exit /b 1
)
