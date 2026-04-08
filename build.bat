@echo off
chcp 65001 >nul
for /f "delims=" %%I in ('powershell -noprofile -sta -command "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object System.Windows.Forms.FolderBrowserDialog; $f.Description='Select image folder'; if($f.ShowDialog() -eq 'OK'){$f.SelectedPath}"') do set dir=%%I
if "%dir%"=="" exit /b
echo Selected: %dir%
set /p confirm="Press Enter to confirm, or Ctrl+C to cancel..."
cd /d "%~dp0src"
python image_search.py build --dir "%dir%"
pause
