# Pipeline và giới hạn cần kiểm chứng

Ứng dụng dịch Việt ⇄ Trung theo lượt. Capture/endpoint dùng hàng đợi riêng với
inference; sau endpoint, ASR tạo transcript, NLLB dịch, Piper sinh từng cụm và
playback phát âm thanh. Chế độ auto nhận ngôn ngữ từng utterance; manual cố định
chiều. Runtime có cancellation/generation, queue giới hạn và GUI watchdog.

ASR dùng PhoWhisper CT2 cho tiếng Việt và Whisper-small cho tiếng Trung. NMT dùng
NLLB-200-distilled-600M; TTS dùng hai voice Piper cố định. Backend/device/cache thật
phải đọc từ log mỗi phiên. CPU/GPU được chọn theo môi trường, không mặc định xem
mọi lần chạy là CPU. Không có voice cloning hoặc tách hai người nói chồng nhau.

Vừa thu vừa phát ở cấp worker không chứng minh full-duplex âm học. AEC NLMS cần
hiệu chuẩn loopback/clock/delay và thử echo-only, near-end-only, double-talk trên
mic/loa thật. Barge-in là tùy chọn. Không coi endpoint + utterance inference là
simultaneous interpretation hoặc token-streaming. TTS chunk playback không làm
ASR/NMT thành streaming.

Có [bộ bằng chứng 08/11/2026](evidence/README.md): một phiên corpus có lỗi và
7 lượt microphone xác minh UX một phần. Làm theo
[runbook 5 log](docs/EVIDENCE_RUNBOOK_VI.md) để tạo phép đo độc lập tiếp theo.
Unit test chỉ kiểm tra logic với fixture;
WAV replay không thay thế mic thật; driver onset không phải acoustic onset.
Không cộng các profile graph Qualcomm thành response time toàn ứng dụng.

Model và engine có điều khoản riêng; xem [nguồn model](models/README.md).
