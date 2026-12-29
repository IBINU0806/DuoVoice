# DuoVoice

DuoVoice là dự án dịch giọng nói Việt ⇄ Trung chạy ngoại tuyến trên máy cá nhân (Windows & Linux ARM64). Ứng dụng nhận diện ngôn ngữ theo từng lượt nói, dịch câu và đọc bản dịch bằng Piper. Bạn cũng có thể chọn chiều dịch hoặc xử lý hàng loạt tệp WAV.

[OneVoice Work · bản thử Android và mã nguồn iOS](mobile/README.md) dành cho nhà máy, kho, xưởng và công trường. Có chế độ dùng chung máy, phòng đôi và phát thông báo nhóm.

Xem [kế hoạch phát triển DuoVoice (OneVoice Work) cho Android và iOS](docs/mobile/ROADMAP.md) với tiếng Việt, Anh, Hàn và Trung.
Giai đoạn chuẩn bị có [hồ sơ G0](docs/mobile/g0/README.md) và [bản mẫu hội thoại để thử trên trình duyệt](docs/mobile/g0/prototype.html).

## Chạy trên Windows

Cần Windows x64, Python 3.12 x64 có Tcl/Tk và Git LFS. Các model và thư viện cài đặt được lưu cùng mã nguồn qua Git LFS. Hãy tải đủ tệp trước khi chuyển sang chế độ ngoại tuyến.

```powershell
git lfs install
git clone https://github.com/IBINU0806/DuoVoice.git
cd DuoVoice
git lfs pull
cd DuoVoice
.\setup_offline.bat
.\run_offline.bat
```

Nếu môi trường đã sẵn sàng, mở `DuoVoice\run_offline.bat`. Chọn mic và loa, chờ tải model rồi nhấn **BẮT ĐẦU HỘI THOẠI**. Nói luân phiên và ngừng một nhịp sau mỗi câu. Dùng tai nghe để giảm tiếng vọng.

## Phát triển

| Thành phần | Vị trí |
| --- | --- |
| Cài đặt và lệnh CLI | [DuoVoice](DuoVoice/README.md) |
| Thu âm, nhận dạng, dịch và đọc | [Pipeline](DuoVoice/pipeline.py) và [cấu hình](DuoVoice/config.py) |
| Giao diện | [Tkinter](DuoVoice/ui/app_gui.py) |
| Xử lý WAV theo danh sách | [Chế độ batch](DuoVoice/README.md#dịch-hàng-loạt) |
| Kiểm thử và hiệu năng | [Tests](DuoVoice/tests/) và [benchmark](DuoVoice/docs/BENCHMARKS.md) |
| Chạy trên AIBox | [Linux ARM64](DuoVoice/campus_8550/README_VI.md) |
| Model và thư viện | [Cấu trúc model](DuoVoice/models/README.md) và [thông tin bên thứ ba](DuoVoice/docs/THIRD_PARTY_NOTICES.md) |

Các giới hạn hiện tại gồm tiếng nói chồng nhau, tiếng vọng, nhận dạng số và thuật ngữ. Xem [kiến trúc và giới hạn](DuoVoice/PIPELINE_ASSESSMENT.md) trước khi đánh giá chất lượng.
