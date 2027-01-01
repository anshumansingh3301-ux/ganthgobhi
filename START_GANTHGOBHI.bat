@echo off
title GanthGobhi
echo GanthGobhi
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_recmind.ps1" %*
if errorlevel 1 pause
