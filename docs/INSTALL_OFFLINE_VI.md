# Cài và chạy bản nộp offline

Thực hiện tại thư mục gốc gói OneVoice_DuoVoice_C.T.L.B.T_Submission.
Cần Windows x64, **CPython 3.12 x64 đầy đủ Tcl/Tk**, ít nhất 12 GB đĩa trống.
Máy đã thử có RAM 16 GB; để đủ RAM trống trước khi mở model.

## Trước khi ngắt mạng

1. Cài Python 3.12 x64, chọn Tcl/Tk và Add Python to PATH; mở terminal mới.
2. Nếu tải gói từ Git LFS, chạy git lfs pull để lấy payload thật. Nếu được chép
   thư mục đầy đủ thì không cần Git để dùng app.
3. Kiểm tra python --version là 3.12.x và python -m tkinter mở được cửa sổ thử.
   Đóng cửa sổ này trước khi tiếp tục.

Python không nằm trong wheelhouse. Không chép myenv từ máy phát triển sang máy khác.

## Cài một lần

~~~powershell
.\setup_offline.bat
~~~

Script tạo myenv tại máy hiện tại, cài 70 dependency bằng --no-index từ wheelhouse
với SHA-256 trong requirements-offline.lock.txt, chạy pip check, ghép NLLB từ
3 transport part và xác thực manifest. Không tự tải model hay package từ mạng.
Chờ báo thành công; phần hash model có thể mất thời gian.

## Chạy những lần sau

~~~powershell
.\run_offline.bat
~~~

Chọn Mic/Loa, chờ sẵn sàng, giữ bật Tự nhận Việt ⇄ Trung rồi bắt đầu hội thoại.
Hai người nói luân phiên và ngừng một nhịp sau mỗi câu. Không phải đảo chiều tay.
Muốn CLI: run_cli.bat --pair auto; có thể cố định bằng --pair vi-zh hoặc --pair zh-vi.

## Kiểm tra lại

~~~powershell
.\verify_submission.bat
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe -m pip check
~~~

Không cần chạy setup mỗi lần. Không đổi tên/di chuyển venv đã tạo. Khi chuyển gói
sang máy hoặc đường dẫn khác, tạo lại môi trường trên máy đó bằng setup.

Nếu thiếu Tcl/Tk, sửa bộ cài CPython; pip không cài được thành phần hệ thống này.
Nếu venv cũ trỏ tới Python không tồn tại, đổi tên thư mục myenv cũ để giữ dự phòng,
rồi chạy setup tạo môi trường mới.

Nếu gặp Git LFS pointer hoặc sai hash, lấy lại payload gốc khi có mạng; không sửa
manifest để bỏ qua lỗi. Thiếu NLLB đã ghép thì chạy
.\myenv\Scripts\python.exe tools\prepare_models.py.

Quyền microphone và mức âm lượng cần được bật trong Windows. Chọn thiết bị bằng
GUI hoặc run_cli.bat --list-devices rồi dùng --mic-device ID.
GUI lưu stack khi đứng quá 10 giây tại cache/diagnostics, không ghi audio/transcript.

Qualcomm SDK là workflow phát triển tùy chọn, không thuộc 70 wheel offline và
không cần cho demo PC. Xem README ở gốc gói để biết tính năng và giới hạn.
