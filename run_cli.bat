@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
set HF_HUB_OFFLINE=1
set TRANSFORMERS_OFFLINE=1
set DUOVOICE_ALLOW_ONLINE_TTS=0
setlocal enabledelayedexpansion
title DuoVoice - Industrial Speech Translation (Console CLI)
cd /d "%~dp0"

echo ================================================================
echo   DUOVOICE - REAL-TIME SPEECH TRANSLATION SYSTEM
echo   Phase 3 Prototype Submission - Local PC Runtime (CLI)
echo ================================================================

if exist "%~dp0myenv\Scripts\python.exe" (
    set "PY_BIN=%~dp0myenv\Scripts\python.exe"
) else (
    echo [ERROR] Môi trường Python 'myenv' chưa được cài đặt!
    echo Vui lòng chạy 'setup_offline.bat' để tạo môi trường và cài đặt dependencies offline.
    echo.
    pause
    exit /b 1
)

echo Using Python runtime: !PY_BIN!
echo Launching DuoVoice Console Interface...
echo.

"!PY_BIN!" app.py %*
set "APP_EXIT_CODE=%ERRORLEVEL%"

if %APP_EXIT_CODE% NEQ 0 (
    echo.
    echo [ERROR] Application exited with error code %APP_EXIT_CODE%.
    pause
)
exit /b %APP_EXIT_CODE%
