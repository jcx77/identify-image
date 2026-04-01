@echo off
echo ========================================
echo   Reinstalling PyTorch (CPU version)
echo ========================================
echo.

echo Step 1: Uninstalling old PyTorch...
pip uninstall torch torchvision -y

echo.
echo Step 2: Installing PyTorch CPU version...
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

echo.
echo ========================================
echo   Installation complete!
echo ========================================
echo.
echo Next: Run build.bat to create index
echo.
pause
