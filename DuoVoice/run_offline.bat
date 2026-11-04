@echo off
setlocal
set "DUOVOICE_ALLOW_ONLINE_TTS=0"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
call "%~dp0run_gui.bat" %*
exit /b %ERRORLEVEL%
