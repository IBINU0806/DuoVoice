# DuoVoice

Chạy các lệnh sau từ thư mục `DuoVoice`. Ứng dụng hỗ trợ hội thoại Việt ⇄ Trung trên Windows x64 với Python 3.12 và Tcl/Tk.

## Cài đặt ngoại tuyến

Sau khi tải đầy đủ bằng Git LFS, chạy `.\setup_offline.bat`. Script tạo `myenv`, cài các wheel theo SHA-256, ghép ba phần trọng số NLLB và kiểm tra model. Chạy `.\verify_offline.bat` để kiểm tra lại. Không sao chép thư mục `myenv` giữa các máy.

Nếu Git LFS chưa tải đủ dữ liệu, chạy `git lfs pull` từ thư mục gốc khi có mạng. Xem [các đường dẫn model](models/README.md).

## Cài đặt môi trường phát triển

Có thể cài thư viện trực tiếp khi có mạng. Sau bước này vẫn cần chuẩn bị model.

```powershell
python -m venv myenv
.\myenv\Scripts\python.exe -m pip install torch==2.11.0+cpu torchaudio==2.11.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\myenv\Scripts\python.exe -m pip install -r requirements.txt
.\myenv\Scripts\python.exe -m pip check
.\myenv\Scripts\python.exe tools\prepare_models.py
```

`requirements-qualcomm.txt` chỉ cần cho quy trình AI Hub. Giữ thông tin xác thực ở máy cá nhân.

## Hội thoại

```powershell
.\run_offline.bat
.\run_cli.bat --list-devices
.\run_cli.bat --pair auto
.\run_cli.bat --pair vi-zh
.\run_cli.bat --pair zh-vi
```

Chọn một lệnh cho mỗi lần chạy. GUI có hai tab **Hội thoại trực tiếp** và **Thử câu & dữ liệu**. Nút **NGẮT PHÁT** hủy lời đọc đang phát và phản hồi đang chờ. CLI nhận thêm `--mic-device` và ID thiết bị. Nhấn Ctrl+C để dừng.

`run_offline.bat` và `run_eval.bat` tắt tải model từ mạng và tắt TTS trực tuyến. Launcher phát triển cho phép thử Edge TTS khi bạn đặt `DUOVOICE_ALLOW_ONLINE_TTS=1`. Cache giọng đọc nằm ở `cache/speech_v2/`. GUI ghi chẩn đoán treo giao diện tại `cache/diagnostics/`.

## Dịch hàng loạt

Tạo `input/manifest.csv` mã hóa UTF-8 với đường dẫn WAV tương đối. WAV đầu vào cần mono PCM16, 16 kHz.

```csv
id,audio,direction
sample_1,audio/sample_1.wav,vi2zh
sample_2,audio/sample_2.wav,zh2vi
```

```powershell
.\run_eval.bat .\input .\outputs\run_01
```

**Dùng thư mục đầu ra mới, riêng biệt.** Lần chạy đầu sẽ xóa nội dung có sẵn trong thư mục đích nếu thiếu tệp `STARTED`. Để tiếp tục sau gián đoạn, giữ nguyên danh sách và đường dẫn đầu ra. Kết quả gồm `result.csv`, `log.txt`, WAV mono PCM16 24 kHz trong `audio/` và tệp `DONE`. Mỗi câu có giới hạn 60 giây.

## Kiểm tra

```powershell
.\myenv\Scripts\python.exe test_system.py
```

Để chạy thêm các ca kiểm thử batch dùng pytest, cài pytest vào môi trường phát triển rồi chạy `.\myenv\Scripts\python.exe -m pytest tests`. Xem [hướng dẫn benchmark](docs/BENCHMARKS.md) để đo bằng model thực.
