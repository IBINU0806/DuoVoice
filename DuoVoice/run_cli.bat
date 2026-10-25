@echo off
setlocal enabledelayedexpansion
title DuoVoice - Industrial Speech Translation (Console CLI)
cd /d "%~dp0"

echo ================================================================
echo   DUOVOICE - REAL-TIME SPEECH TRANSLATION SYSTEM
echo   Phase 3 Prototype Submission - 100%% Offline Mode (CLI)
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
echo Launching DuoVoice Console Interface...
echo.

"!PY_BIN!" app.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Application exited with error code %ERRORLEVEL%.
    pause
)
