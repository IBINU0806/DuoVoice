@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-Campus.ps1" -Pack "%~dp0."
if errorlevel 1 pause
