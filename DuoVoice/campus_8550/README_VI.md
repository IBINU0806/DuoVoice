# OneVoice trên AIBox KIMQ8550

Pipeline chạy trên CPU của thiết bị Linux ARM64. Công cụ SNPE đo riêng encoder nhận dạng và vocoder Piper tiếng Việt trên DSP.

## Chuẩn bị gói

Từ DuoVoice, cần có model đã ghép, tệp ONNX trong `models/deployment/`, dữ liệu hiệu chuẩn tương ứng trong `.system_generated/aihub_data_v1/`, ADB cho Windows và thư mục tài nguyên ARM64. Thư mục tài nguyên gồm bộ wheel có khóa phiên bản cho Python 3.10 và 3.12, tài liệu thiết bị, bootstrap và SDK tương thích. Các tài nguyên thiết bị này được giữ cục bộ.

```powershell
.\myenv\Scripts\python.exe campus_8550\campus.py build --assets .system_generated\campus8550_prepared --output ..\campus_8550_ready
.\myenv\Scripts\python.exe campus_8550\campus.py verify --pack ..\campus_8550_ready
```

## Trên thiết bị

Mở `CHAY_CAMPUS.bat` từ thư mục gói. Chọn **Prepare** để chép và cài đặt qua USB ADB. Sau khi chuẩn bị xong, ngắt mạng trên box để chạy các phép đo offline. Menu hỗ trợ benchmark, hội thoại trực tiếp, đo từng thành phần, xuất báo cáo và thu kết quả.

Muốn dùng mic và loa laptop, xem [hướng dẫn USB](LAPTOP_AUDIO_VI.md). Xem [quy trình SDK](SDK_WORKFLOW_VI.md) trước khi dùng công cụ tăng tốc. Mỗi lần chạy có thể lưu âm thanh và bản dịch trong thư mục kết quả cục bộ.
