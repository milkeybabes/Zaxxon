@echo off
cd /d "%~dp0"
python play.py --replay alt --from-frame 6600
if errorlevel 1 pause
