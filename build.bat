@echo off
for /f "delims=" %%I in ('powershell -noprofile -command "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object System.Windows.Forms.FolderBrowserDialog; $f.Description='选择图片文件夹'; if($f.ShowDialog() -eq 'OK'){$f.SelectedPath}"') do set dir=%%I
if "%dir%"=="" exit /b
cd /d "%~dp0src"
python image_search.py build --dir "%dir%"
pause
