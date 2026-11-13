@echo off
title OneVoice - Laptop Audio USB
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-Laptop-Audio.ps1" %*
pause
