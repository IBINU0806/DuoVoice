# README_EVAL

- Team name: C.T.L.B.T
- Registered language pair: Vietnamese ⇄ Mandarin Chinese (`vi2zh`, `zh2vi`)
- Packaging format: cli
- Device and operating system used in the demo video: Acer Swift SFG14-73 laptop, Intel(R) Core(TM) Ultra 7 155H, 16 GB RAM, Microsoft Windows 11 Home Single Language 26H2 (Build 26300.9974, x64), local offline CPU inference
- Total time to process the full observe dataset (minutes), for judging schedule planning: 26.02 minutes on the provided 360-file Vie–Man self-test set (180 `vi2zh` + 180 `zh2vi`, wall-clock including ~2.12 min initial model load; 23.86 minutes cumulative utterance time; actual observe runtime scales with dataset size and duration)

## For CLI packages only

- Required device and operating system: Microsoft Windows 11 x64 (tested on Windows 11 Home Single Language 26H2 Build 26300.9974 x64; Acer Swift SFG14-73 / Intel Core Ultra 7 155H / 16 GB RAM or comparable x64 CPU PC recommended to match demo hardware, with at least 12 GB free disk space for `DuoVoice_CTLBT_Eval_Windows_x64.zip`, extracted folder, and outputs)
- Is setup required, and does it require administrator privileges: No setup required and no administrator privileges required. The package bundles CPython 3.12.8 x64, all Python libraries, and all 27 offline model/tokenizer/config files; extract to a writable local folder and run `.\run_eval.bat`.

## Additional notes

### Bản khai theo mẫu tiếng Việt (Riêng cho gói CLI)

- Tên đội: C.T.L.B.T
- Cặp ngôn ngữ đăng ký: tiếng Việt ⇄ tiếng Trung phổ thông (`vi2zh`, `zh2vi`)
- Cách đóng gói: `cli` (`DuoVoice_CTLBT_Eval_Windows_x64.zip`)
- Thiết bị và hệ điều hành trong video demo: Acer Swift SFG14-73, Intel Core Ultra 7 155H, 16 GB RAM, Microsoft Windows 11 Home Single Language 26H2 (Build 26300.9974, 64-bit)
- Tổng thời gian chạy hết bộ observe data (phút), để BGK sắp lịch chấm: 26.02 phút trên bộ tự kiểm thử 360 tệp Vie–Man (180 `vi2zh` + 180 `zh2vi`, tính cả thời gian nạp model; tổng `duration_ms` cộng dồn là 23.86 phút)
- Thiết bị và hệ điều hành cần chuẩn bị: Windows 11 x64 (phiên bản 26H2 Build 26300 trở lên hoặc tương đương máy demo Intel Core Ultra 7 155H / 16 GB RAM), trống tối thiểu 12 GB
- Có bước setup không, có cần quyền quản trị không: Không có bước setup và không cần quyền quản trị (giải nén rồi chạy `.\run_eval.bat`).

### DuoVoice — Thiết bị và cách chạy (Run instructions)

Đề xuất BGK dùng Windows 11 x64 (tương đương máy demo Acer Swift SFG14-73, Intel Core Ultra 7 155H, 16 GB RAM, Windows 11 Home Single Language 26H2 Build 26300.9974 x64), với ít nhất 12 GB trống cho ZIP, thư mục giải nén và kết quả. Gói có sẵn CPython 3.12.8 x64, thư viện và toàn bộ model. Chỉ cần giải nén vào thư mục cục bộ có quyền ghi. Không có bước setup và không cần quyền quản trị.

1. Giải nén `DuoVoice_CTLBT_Eval_Windows_x64.zip` vào một đường dẫn ngắn, ví dụ `C:\DuoVoice`.
2. Chuẩn bị thư mục input chứa `manifest.csv` (`id,audio,direction`) và các WAV PCM 16-bit, mono, 16 kHz. Cột `audio` là đường dẫn tương đối với thư mục input. Hai chiều hỗ trợ là `vi2zh` và `zh2vi`.
3. Ngắt kết nối mạng của máy chấm. Mở PowerShell tại thư mục chứa `run_eval.bat` và chạy lệnh dưới đây (hỗ trợ cả đường dẫn có dấu cách khi bọc trong ngoặc kép). Đối số thứ hai phải là thư mục dành riêng cho kết quả; khi bắt đầu lượt mới (không có `STARTED`), CLI dọn nội dung bên trong thư mục đó (giữ nguyên thư mục gốc).

```powershell
.\run_eval.bat "C:\OVAC\input" "C:\OVAC\output"
$LASTEXITCODE
```

CLI hiển thị tiến độ từng câu (`1/360 ...`). Mã thoát `0` báo đã xử lý hết manifest (lỗi nghiêm trọng không chạy được manifest trả về mã khác `0`). Xem trạng thái từng câu trong `result.csv` (UTF-8 không BOM, LF), các WAV đầu ra tại `audio/<id>.wav`, nhật ký tại `log.txt` và tổng kết tại `DONE` (`team=C.T.L.B.T total=... ok=... elapsed_s=...`). Nếu bị ngắt giữa chừng, chạy lại đúng lệnh với cùng manifest và thư mục output (giữ nguyên `STARTED`) để tiếp tục từ câu chưa xong. Dùng thư mục output mới cho bộ input khác.

### Đối chiếu bản demo (Demo alignment)

Gói dựa trên bản `finish-v1`, runtime `duovoice-offline-20261109-0bed2653a`. Toàn bộ 27 tệp model, tokenizer và cấu hình khớp SHA-256 trong `docs/MODEL_MANIFEST.json`, và mã nguồn dùng chung (`config.py`, `pipeline.py`, `asr/`, `audio/`, `nmt/`, `tts/`, `ui/`) khớp nguyên bản ZIP demo đã nộp. CLI đưa WAV qua frontend âm thanh và bộ tách phát ngôn của demo, chọn chiều theo manifest, rồi ghi tiếng dịch thành WAV mono 24 kHz PCM16 chuẩn hóa quanh −23 LUFS với giới hạn đỉnh −1 dBFS. Các model được dùng lại giữa các câu; khi một câu vượt quá 60 giây, CLI dừng tiến trình worker của câu đó và nạp lại model để tiếp tục. Lệnh eval duy nhất của gói CLI là `run_eval.bat`; ngoài ra có `run_demo.bat` để mở giao diện demo (và tự chuyển sang `run_eval.bat` nếu cạnh launcher có `ovac_eval/input/manifest.csv`).

### Tự kiểm thử (Self-test & disclosures)

Dữ liệu nguồn nằm trong `data/Vie-Man dataset/Vie_voice` và `Man_voice` của bản đã nộp. Các bản sao đầu vào được chuyển thành WAV PCM16, mono, 16 kHz trước khi chạy. ID gồm chiều dịch và mã mẫu gốc, ví dụ `vi2zh_VM_0223` tương ứng với `Vie_voice/VM-0223.wav`.

- Kết quả thực thi trên bộ 360 tệp mẫu: 360 `ok` (180 `vi2zh` + 180 `zh2vi`). Tổng thời gian đồng hồ từ lúc bắt đầu đến `DONE` là 26.02 phút (`elapsed_s=1561.27`); tổng `duration_ms` của 360 câu là 1431690 ms (23.86 phút), khớp thời gian chạy thực tế sau khi trừ ~2,12 phút nạp model ban đầu. Các trạng thái phản ánh việc thực thi kỹ thuật; chất lượng dịch do BGK chấm riêng.
- Kết quả nguyên bản nằm trong `selftest_output/` (`STARTED`, `result.csv`, `log.txt`, `DONE`, 360 WAV trong `audio/`). Tệp `manifest.csv` đi kèm là đầu vào của lượt chạy này. SHA-256 của toàn bộ 367 tệp nộp kèm được liệt kê và đối chiếu khớp trong `checksums.txt`.
- Kiểm tra edge case riêng: với một WAV hỏng giữa hai câu hợp lệ cho kết quả lần lượt `ok`, `error`, `ok` (không sinh WAV cho câu `error`); việc dừng đột ngột và khởi động lại giữa chừng bảo toàn WAV và các dòng `result.csv` đã ghi; một phép thử với worker mô phỏng bị treo xác nhận watchdog timeout 60 giây (`timeout`, không sinh WAV) và khả năng nạp lại để xử lý tiếp dòng kế tiếp (`unsupported`).
- Kiểm tra âm lượng & tiếng nói trực tiếp trên `selftest_output/audio/`: cả 360/360 WAV đều là mono PCM16 24 kHz, không im lặng (`0.39s`–`56.35s`), đỉnh từ `-10.55` đến `-4.92 dBFS` (đạt `<= -1 dBFS`), loudness đo bằng `torchaudio.functional.loudness` từ `-23.00` đến `-22.98 LUFS`. Trên hai mẫu cuối `vi2zh_VM_0223.wav` và `zh2vi_VM_0223.wav`, phép đo FFmpeg `ebur128` đều đạt `-22.9 LUFS` (true peak `-10.2 dBFS` và `-8.1 dBFS`) và bộ nhận diện tiếng nói offline nhận đúng ngôn ngữ đích (`zh` và `vi`). Phần nghe đối soát trực tiếp bởi người biết hai ngôn ngữ vẫn chưa thực hiện.
- Hiện tượng model giữ nguyên để khớp demo: mẫu `vi2zh_VM_1475` có hiện tượng lặp từ ở NLLB (`proc_ms = 48457 < 60000`, độ dài WAV `56.35s`, `status = ok`) và được giữ nguyên vì dùng đúng model/pipeline bản demo.
- Giới hạn môi trường tự kiểm thử: lượt 360 tệp chạy từ bản ZIP giải nén mới (`.system_generated/Eval Test`) trên máy Windows phát triển với model cục bộ và biến môi trường tắt tải mạng (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `DUOVOICE_ALLOW_ONLINE_TTS=0`). Đội chưa chạy lại lượt này trên một máy Windows độc lập thứ hai đã tắt toàn bộ adapter mạng.
