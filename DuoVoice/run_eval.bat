@echo off
setlocal DisableDelayedExpansion
if "%~1"=="" goto usage
if "%~2"=="" goto usage
if not "%~3"=="" goto usage
set "HF_HUB_OFFLINE=1"
set "HF_HUB_DISABLE_TELEMETRY=1"
set "TRANSFORMERS_OFFLINE=1"
set "DUOVOICE_ALLOW_ONLINE_TTS=0"
set "HF_HOME=%~dp0cache\hf"
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
set "PYTHONPATH="
set "PYTHONHOME="
set "PATH=%~dp0python;%SystemRoot%\System32;%SystemRoot%"
set "PY_EXE=%~dp0python\python.exe"
if not exist "%PY_EXE%" set "PY_EXE=%~dp0myenv\Scripts\python.exe"
"%PY_EXE%" -s -B -X utf8 -u "%~dp0eval_mode.py" "%~f1" "%~f2"
exit /b %errorlevel%
:usage
echo Usage: run_eval.bat "input directory" "dedicated output directory" 1>&2
exit /b 2
