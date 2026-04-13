@echo off
chcp 65001 >nul 2>&1
echo ============================================================
echo   Installing dependencies, please wait...
echo ============================================================
echo.

echo [1/2] Installing PyTorch (CPU)...
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] PyTorch install failed. Check your network and retry.
    pause
    exit /b 1
)

echo.
echo [2/2] Installing other dependencies...
pip install transformers pillow numpy faiss-cpu flask onnxruntime
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Install failed. Check your network and retry.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   All dependencies installed successfully!
echo   Next: double-click build.bat to build index
echo   Then: double-click start.bat to start search
echo ============================================================
pause
