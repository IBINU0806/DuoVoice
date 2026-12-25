# Dùng mic và tai nghe laptop với AIBox qua USB

Mở `CHAY_MIC_LAPTOP.bat` tại thư mục gốc OneVoice trên laptop. File gọi `Start-Laptop-Audio.ps1`, dùng kết nối đã lưu sau Prepare, chép riêng cầu âm thanh vào results trên box, nạp model rồi mở console hội thoại. Giữ USB ADB và nguồn; ngắt Ethernet/Wi-Fi trên box. Không chạy song song với menu 3 hoặc một cầu âm thanh khác.

Laptop chỉ thu/phát, đổi sample rate và truyền PCM qua ADB localhost. PhoWhisper/Whisper, NLLB và Piper chạy CPU trên AIBox. Không gọi dịch vụ cloud. Bản này dùng nút Enter xác định biên câu, không phải VAD hội thoại tự động hay acoustic full-duplex.

1. Chờ `READY` và `Enter to speak`.
2. Nhấn Enter bắt đầu thu; nói rõ vào mic; nhấn Enter lần nữa để gửi. Tối đa 30 giây audio/câu; nếu hết 30 giây vẫn cần Enter để gửi.
3. Chờ ASR/bản dịch và nghe lời đọc trong tai nghe laptop. Không thu câu mới trong lúc máy đọc.
4. Gõ `vi` để cố định Việt → Trung, `zh` cho Trung → Việt, `auto` để tự nhận. Các mode được ghi đúng trong log; không tự ép nhãn từ reference benchmark.
5. Gõ `heard` chỉ sau khi thật sự nghe output; `note ...` ghi điều kiện/nhận xét. `finish` kết thúc kịch bản, `stop` kết thúc sớm. Chờ thu kết quả xong trước khi đóng cửa sổ.

Muốn đổi thiết bị, xem danh sách bằng Python sounddevice rồi chạy `Start-Laptop-Audio.ps1 -Mic ID_THAT -Speaker ID_THAT`. ID có thể đổi khi rút/cắm USB; không dùng ID mẫu nếu thiết bị đã thay đổi. Cần Python/venv Windows tại DuoVoice/myenv đã cài sounddevice, numpy, scipy, soundfile; không dùng venv ARM64 trên laptop.

Kết quả mỗi lần chạy nằm trong `campus_results_usb_audio_YYYYMMDD_HHMMSS`: log server, dữ liệu laptop và bản sao evidence trên box. Input/output WAV, transcript/translation, lỗi, mode, runtime/model hashes và trạng thái mạng được giữ riêng.

`recording_stop_to_response_ms` gồm upload USB + xử lý box + download. `recording_stop_to_playback_call_ms` tính tới lời gọi phát trên laptop, không phải lúc âm thanh thực tới tai; người dùng nhấn dừng thu, không phải mốc frame speech cuối của benchmark cũ. Đừng so trực tiếp hai định nghĩa hoặc gộp vào số đo cũ.

Nếu mở lại báo bridge đang chạy, dùng cửa sổ hiện tại hoặc gõ finish/stop trước. Nếu startup timeout, script giữ log và chỉ gửi ngắt tới PID thuộc phiên do chính nó tạo; không sửa hệ thống hoặc xóa kết quả cũ.
