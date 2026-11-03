@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
setlocal enabledelayedexpansion
title DuoVoice - Industrial Speech Translation (Minimal GUI)
cd /d "%~dp0"

echo ================================================================
echo   DUOVOICE - REAL-TIME SPEECH TRANSLATION SYSTEM
echo   Phase 3 Prototype Submission - Local PC Runtime
echo ================================================================

:: Check and activate project virtual environment if available
if exist "%~dp0myenv\Scripts\activate.bat" (
    call "%~dp0myenv\Scripts\activate.bat"
    set "PY_BIN=%~dp0myenv\Scripts\python.exe"
) else if exist "myenv\Scripts\activate.bat" (
    call "myenv\Scripts\activate.bat"
    set "PY_BIN=myenv\Scripts\python.exe"
) else (
    set "PY_BIN=python"
)

echo Using Python runtime: !PY_BIN!
echo Launching DuoVoice Minimal GUI...
echo.

"!PY_BIN!" ui\app_gui.py
set "APP_EXIT_CODE=%ERRORLEVEL%"

if %APP_EXIT_CODE% NEQ 0 (
    echo.
    echo [ERROR] Application exited with error code %APP_EXIT_CODE%.
    pause
)
exit /b %APP_EXIT_CODE%
