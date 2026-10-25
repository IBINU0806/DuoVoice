@echo off
setlocal enabledelayedexpansion
title DuoVoice - 100-Sentence Industrial Benchmark Suite
cd /d "%~dp0"

echo ================================================================
echo   DUOVOICE - AUTOMATED BENCHMARK SUITE (100 SENTENCES)
echo   Phase 3 Prototype Submission - Offline Verification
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
echo Running Benchmark...
echo.

"!PY_BIN!" benchmarks\run_full_benchmark.py

echo.
echo ================================================================
echo Benchmark finished. Results saved in benchmarks\ directory.
echo ================================================================
pause
