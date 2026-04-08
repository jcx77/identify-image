@echo off
set HF_ENDPOINT=https://hf-mirror.com
cd /d "%~dp0src"
python start_web.py
pause
