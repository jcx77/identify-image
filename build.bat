@echo off
chcp 65001 >nul
for /f "delims=" %%I in ('powershell -noprofile -sta -command "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object System.Windows.Forms.FolderBrowserDialog; $f.Description='选择图片文件夹'; if($f.ShowDialog() -eq 'OK'){$f.SelectedPath}"') do set dir=%%I
if "%dir%"=="" exit /b
echo 已选择文件夹: %dir%
set /p confirm="按回车确认，或 Ctrl+C 取消..."
cd /d "%~dp0src"
python image_search.py build --dir "%dir%"
pause
