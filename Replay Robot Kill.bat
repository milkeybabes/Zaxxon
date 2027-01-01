@echo off
cd /d "%~dp0"
python play.py --replay full --from-frame 6600
if errorlevel 1 pause
