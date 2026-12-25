@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
setlocal enabledelayedexpansion
title DuoVoice - Verify Offline Installation
cd /d "%~dp0"

echo =================================================================
echo   DUOVOICE - KIEM TRA BO CAI OFFLINE
echo =================================================================
echo.

if exist "%~dp0myenv\Scripts\python.exe" (
    set "PY_BIN=%~dp0myenv\Scripts\python.exe"
) else (
    echo [WARN] 'myenv' chua duoc tao. Dang thu kiem tra bang python he thong...
    set "PY_BIN=python"
)

"!PY_BIN!" "%~dp0tools\verify_package.py"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [FAIL] Kiem tra toan ven phat hien loi!
    pause
    exit /b 1
) else (
    echo.
    echo [PASS] Bo cai offline hop le.
    pause
)
