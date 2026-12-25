# Đo hiệu năng

Từ thư mục DuoVoice, chọn một thư mục mới cho từng phép đo. Lệnh dưới đây chạy thử một phiên ngắn với dữ liệu mẫu, không phát ra loa.

```powershell
$py = (Resolve-Path .\myenv\Scripts\python.exe).Path
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:DUOVOICE_ALLOW_ONLINE_TTS = '0'
$suite = ".system_generated\benchmark_$(Get-Date -Format yyyyMMdd_HHmmss)"
& $py benchmarks\evidence_suite.py prepare --suite-dir $suite
& $py benchmarks\evidence_suite.py run --suite-dir $suite --runs 1 --limit 2 --no-playback
& $py benchmarks\evidence_suite.py quality --suite-dir $suite
& $py benchmarks\evidence_suite.py export --suite-dir $suite
```

Bỏ `--limit` để đo toàn bộ tập dữ liệu. Bỏ `--no-playback` để đo thêm thời điểm phát ước tính từ trình điều khiển. Tệp kết quả ghi riêng các lượt khởi động, lỗi và lần dùng cache.

- Độ trễ từ khi ngừng nói đến lúc có âm thanh đầu tiên khác với thời gian tạo xong cả câu.
- RAM là số đo lấy mẫu của cây tiến trình. Số liệu VRAM có thể thiếu.
- Người đánh giá có thể điền `quality_review.csv` rồi chạy lại bước xuất báo cáo. Các điểm để trống thể hiện chưa đánh giá.
- Khi cần, dùng `record_device_ux.py` để ghi phiên mic riêng. Phát lại WAV không đo chất lượng thu mic thực.

Thư mục kết quả có thể chứa giọng nói và bản dịch. Giữ ở máy cá nhân và chỉ chia sẻ khi đã kiểm tra nội dung.
