@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
setlocal enabledelayedexpansion
title DuoVoice - Setup Offline Environment
cd /d "%~dp0"

echo =================================================================
echo   DUOVOICE - THIET LAP MOI TRUONG HOAN TOAN OFFLINE (BGK)
echo   Target: Windows x64, Python 3.12, Offline Dependencies
echo =================================================================
echo.

:: 1. Kiem tra Python
echo [1/5] Kiem tra trinh thong dich Python tren may...
where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Khong tim thay lenh 'python' tren he thong!
    echo Vui long cai dat Python 3.12 64-bit va tick vao "Add python.exe to PATH".
    pause
    exit /b 1
)

python -c "import sys, platform; sys.exit(0 if (sys.version_info.major == 3 and sys.version_info.minor == 12 and platform.architecture()[0] == '64bit') else 1)" >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] He thong yeu cau CPython 3.12 64-bit.
    echo Python hien tai tren PATH:
    python --version
    echo Vui long dung dung Python 3.12 64-bit.
    pause
    exit /b 1
)
echo [OK] Da xac nhan Python 3.12 64-bit.
echo.

:: 2. Tao moi truong ao myenv
echo [2/5] Tao moi truong ao local (myenv)...
if not exist "%~dp0myenv\Scripts\python.exe" (
    python -m venv "%~dp0myenv"
    if errorlevel 1 (
        echo [ERROR] Khong the tao virtual environment 'myenv'!
        pause
        exit /b 1
    )
    echo [OK] Da tao myenv thanh cong.
) else (
    echo [INFO] Thu muc 'myenv' da ton tai san.
)
echo.

:: 3. Cai dat dependencies tu wheelhouse (hoan toan khong ket noi mang)
echo [3/5] Cai dat dependencies tu thu muc wheelhouse (100%% Offline)...
"%~dp0myenv\Scripts\python.exe" -m pip install --no-index --find-links "%~dp0wheelhouse" --require-hashes -r "%~dp0requirements-offline.lock.txt"
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Cai dat dependencies tu wheelhouse that bai!
    pause
    exit /b 1
)

echo Kiem tra tinh toan ven dependency bang pip check...
"%~dp0myenv\Scripts\python.exe" -m pip check
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Dependency check - pip check bao loi xung dot!
    pause
    exit /b 1
)
echo [OK] Toan bo dependencies da duoc cai dat day du va hop le.
echo.

:: 4. Chuan bi va ghep weights NLLB tu transport parts
echo [4/5] Kiem tra va ghep weights mo hinh (prepare_models.py)...
"%~dp0myenv\Scripts\python.exe" "%~dp0tools\prepare_models.py"
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Ghep mo hinh that bai!
    pause
    exit /b 1
)
echo.

:: 5. Kiem tra tien kiem (Preflight verification)
echo [5/5] Chay kiem tra toan dien bo nop (verify_package.py)...
"%~dp0myenv\Scripts\python.exe" "%~dp0tools\verify_package.py"
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Tien kiem goi nop phat hien loi!
    pause
    exit /b 1
)

echo.
echo =================================================================
echo   [THANH CONG] MOI TRUONG VA MO HINH DA SAN SANG!
echo   Quy vi BGK co the khoi dong ung dung bang:
echo     - Chay giao dien do hoa: run_gui.bat
echo     - Chay dong lenh CLI:     run_cli.bat
echo =================================================================
pause

