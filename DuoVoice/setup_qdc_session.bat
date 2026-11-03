@echo off
chcp 65001 >nul
title DuoVoice - Qualcomm Device Cloud 1-Click Setup & Connect
cd /d "%~dp0"

echo ================================================================
echo   DUOVOICE - TỰ ĐỘNG KẾT NỐI & NẠP MÔ HÌNH LÊN BO MẠCH QDC
echo ================================================================
echo.

set "SESSION_ID=%~1"

if "%SESSION_ID%"=="" (
    set /p "SESSION_ID=Nhập Session ID của phiên QDC (ví dụ sa939563): "
)

if "%SESSION_ID%"=="" (
    echo [LỖI] Chưa nhập Session ID. Thoát...
    pause
    exit /b 1
)

:: Chuẩn hóa nếu người dùng chỉ nhập số ví dụ 939563 -> sa939563
if not "%SESSION_ID:~0,2%"=="sa" (
    set "SESSION_ID=sa%SESSION_ID%"
)

set "KEY_FILE=%~dp0qdc_id_2026-10-28_730.pem"

if not exist "%KEY_FILE%" (
    echo [LỖI] Không tìm thấy file key: %KEY_FILE%
    pause
    exit /b 1
)

echo.
echo [1/3] Khởi động đường hầm SSH Tunnel ngầm (Session: %SESSION_ID%)...
start "QDC-SSH-Tunnel-%SESSION_ID%" /min ssh -i "%KEY_FILE%" -L 5037:%SESSION_ID%.sa.svc.cluster.local:5037 -N sshtunnel@ssh.qdc.qualcomm.com

:: Chờ 3 giây để SSH mở cổng 5037
timeout /t 3 /nobreak >nul

echo [2/3] Kiểm tra kết nối ADB và tự động đẩy mô hình nếu là session mới...
"%~dp0myenv\Scripts\python.exe" "%~dp0auto_prepare_device.py"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [LỖI] Không thể chuẩn bị thiết bị. Vui lòng kiểm tra trạng thái session trên QDC.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo [3/3] Đang đưa bạn vào thẳng bo mạch Snapdragon 8 Gen 2 (kalama:/ #)...
echo       (Gõ 'exit' khi muốn thoát ra)
echo.
"%~dp0adb.exe" shell

echo.
echo ================================================================
echo Đã ngắt phiên shell của thiết bị.
echo ================================================================
