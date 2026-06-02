@echo off
echo Starting Frontend Server...
cd /d "%~dp0frontend"
python -m http.server 3000
pause
