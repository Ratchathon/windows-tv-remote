@echo off
cd /d "%~dp0"
py -3 modes.py restore
if errorlevel 1 pause
