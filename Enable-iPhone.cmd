@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "Start-Process powershell -Verb RunAs -ArgumentList ('-NoProfile -ExecutionPolicy Bypass -File ' + [char]34 + (Resolve-Path 'Enable-Home-Network.ps1').Path + [char]34)"
