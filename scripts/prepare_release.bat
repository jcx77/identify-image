@echo off
chcp 65001 >nul 2>&1
title 准备发布包

echo ============================================================
echo   准备发布包（开发者工具）
echo ============================================================
echo.
echo 此脚本将：
echo   1. 下载嵌入式 Python 3.12
echo   2. 下载所有离线依赖包
echo   3. 复制项目文件到发布目录
echo.

set "RELEASE_DIR=D:\IdentifyImage_发布版"
set "PYTHON_VER=3.12.8"
set "PYTHON_ZIP=python-%PYTHON_VER%-embed-amd64.zip"
set "PYTHON_URL=https://www.python.org/ftp/python/%PYTHON_VER%/%PYTHON_ZIP%"
set "GETPIP_URL=https://bootstrap.pypa.io/get-pip.py"
set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."

:: ============================================================
:: 步骤 1: 下载并配置嵌入式 Python
:: ============================================================
echo [1/4] 准备嵌入式 Python ...
echo.

if exist "%RELEASE_DIR%\python\python.exe" (
    echo Python 已存在，跳过下载。
    goto install_pip
)

echo 下载 %PYTHON_ZIP% ...
powershell -command "Invoke-WebRequest -Uri '%PYTHON_URL%' -OutFile '%TEMP%\%PYTHON_ZIP%'"
if %errorlevel% neq 0 (
    echo [失败] 下载 Python 失败，请检查网络。
    pause
    exit /b 1
)

echo 解压到 %RELEASE_DIR%\python\ ...
if exist "%RELEASE_DIR%\python" rmdir /s /q "%RELEASE_DIR%\python"
mkdir "%RELEASE_DIR%\python"
powershell -command "Expand-Archive -Path '%TEMP%\%PYTHON_ZIP%' -DestinationPath '%RELEASE_DIR%\python' -Force"

echo 启用 import site（让 pip 可用）...
powershell -command "(Get-Content '%RELEASE_DIR%\python\python312._pth') -replace '#import site','import site' | Set-Content '%RELEASE_DIR%\python\python312._pth'"

:install_pip
set "EMBEDDED_PYTHON=%RELEASE_DIR%\python\python.exe"

"%EMBEDDED_PYTHON%" -m pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo 安装 pip ...
    powershell -command "Invoke-WebRequest -Uri '%GETPIP_URL%' -OutFile '%TEMP%\get-pip.py'"
    "%EMBEDDED_PYTHON%" "%TEMP%\get-pip.py" --no-warn-script-location
    if %errorlevel% neq 0 (
        echo [失败] pip 安装失败。
        pause
        exit /b 1
    )
) else (
    echo pip 已存在，跳过。
)

echo.
echo Python 准备完成!

:: ============================================================
:: 步骤 2: 下载离线依赖包
:: ============================================================
echo.
echo [2/4] 下载离线依赖包到 packages\ ...
echo.

if not exist "%RELEASE_DIR%\packages" mkdir "%RELEASE_DIR%\packages"

echo 下载 PyTorch CPU 版本（约 200MB）...
"%EMBEDDED_PYTHON%" -m pip download -d "%RELEASE_DIR%\packages" torch torchvision --index-url https://download.pytorch.org/whl/cpu
if %errorlevel% neq 0 (
    echo [失败] PyTorch 下载失败。
    pause
    exit /b 1
)

echo.
echo 下载其他依赖...
"%EMBEDDED_PYTHON%" -m pip download -d "%RELEASE_DIR%\packages" transformers pillow numpy faiss-cpu flask onnxruntime open-clip-torch deep-translator
if %errorlevel% neq 0 (
    echo [失败] 依赖下载失败。
    pause
    exit /b 1
)

echo.
echo 离线包下载完成!

:: ============================================================
:: 步骤 3: 复制项目文件
:: ============================================================
echo.
echo [3/4] 复制项目文件...
echo.

xcopy /s /y /i "%PROJECT_DIR%\src" "%RELEASE_DIR%\src"
xcopy /s /y /i "%PROJECT_DIR%\models" "%RELEASE_DIR%\models"
copy /y "%PROJECT_DIR%\.env.example" "%RELEASE_DIR%\"
copy /y "%PROJECT_DIR%\README.md" "%RELEASE_DIR%\"
copy /y "%PROJECT_DIR%\setup.command" "%RELEASE_DIR%\"
copy /y "%PROJECT_DIR%\安装.bat" "%RELEASE_DIR%\"
copy /y "%PROJECT_DIR%\启动.bat" "%RELEASE_DIR%\"

:: ============================================================
:: 步骤 4: 完成
:: ============================================================
echo.
echo [4/4] 发布包准备完成!
echo.
echo 发布目录: %RELEASE_DIR%
echo.
echo 目录结构:
echo   python\       - 嵌入式 Python（用户无需安装）
echo   packages\     - 离线依赖包（用户无需联网）
echo   安装.bat      - 用户双击安装依赖
echo   启动.bat      - 用户双击启动程序
echo.
pause
