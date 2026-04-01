@echo off
set /p dir="Input image folder path: "
if "%dir%"=="" exit /b
set dir=%dir:"=%
set HF_ENDPOINT=https://hf-mirror.com
python image_search.py build --dir "%dir%"
pause
