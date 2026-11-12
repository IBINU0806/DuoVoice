# Kiểm tra hồ sơ và kết nối AIBox 8550

Đã đối chiếu ngày 12/11/2026 với [template Google Docs gốc](https://docs.google.com/document/d/1XIet4NzISCvfNRYsF06FWkEordVJetCbqiCZlrIRUtg/edit), hai DOCX trong `Word/`, Brief và hướng dẫn KIMQ8550 trong Drive. Source, model và bộ cài offline đã chuẩn bị; môi trường ARM64, mic/loa và DSP cần chạy thử trên box thực.

## Kết nối khi chạy offline

```text
Laptop Windows ── cáp USB data ── USB-C J0601 của AIBox
                                  │ ADB shell và truyền file
Nguồn 12 V do BTC bố trí ───────── AIBox
Mic USB và tai nghe/USB audio ──── USB-A của AIBox
Ethernet RJ45 và Wi-Fi ─────────── ngắt trên box khi đo/demo
```

Menu hiển thị console trên laptop; model và âm thanh chạy trên box. Không cần HDMI cho luồng USB ADB này. Cáp USB điều khiển không chuyển mic/loa laptop thành mic/loa box.

Sơ đồ trang 3 của user guide ghi USB-C J0601 dùng USB/DisplayPort, micro-USB J1203 dùng console và bốn USB-A. Nếu dùng USB-C → HDMI cho màn hình box, không mặc định vẫn cắm được laptop ADB trên cùng cổng. Khi đó dùng bàn phím trên box để chạy `bash run_box.sh ...`, hoặc console micro-USB do kỹ thuật viên xác nhận. Không giữ thao tác demo offline phụ thuộc SSH qua mạng vừa tắt. Không cần thay USB switch/reset/flash để thử ứng dụng.

Ảnh nguồn/audio trong user guide khác mô tả ngắn trên website. Dùng nguồn/cổng thực tế được BTC xác nhận. ADB không thấy box: kiểm tra cáp data, cổng và Device Manager, nhờ BTC xác nhận driver ADB. Driver fastboot/QDL không tự chứng minh ADB hoạt động.

## Mục 1 Prototype summary

| Trường | Đã chuẩn bị | Sau chạy cần điền |
|---|---|---|
| Team và project | Bản tham chiếu ghi C.T.L.B.T và DuoVoice | Xác nhận tên đăng ký |
| Build | Build ID, manifest SHA-256 và source hashes | Cùng build trong video, package và kết quả |
| Languages | Việt → Trung và Trung → Việt | Các chiều thực có trong microphone records/video |
| Scenario | SCENARIO_30_MIN_VI.md, bàn giao nhà máy | Thời lượng và nhiệm vụ thực hoàn thành |
| Conditions | Lệnh note trong demo | Mic cách bao xa, ồn nền, vai người nói, thiết bị âm thanh |
| Actual device | Probe OS/Python/runtime | Board/SoC, RAM, image version và mic/loa thực; xác nhận với BTC |
| Progress và limits | CPU pipeline offline, controls, trace và cài ARM64 | Không suy ra toàn app NPU/full-duplex từ profile component |

Bản trong `Word/Phase 3/` hiện mô tả Acer/Windows và build `DuoVoice-P3-PC-v1.0`. Nếu nộp demo AIBox, phải cập nhật đồng bộ thiết bị/build/kiến trúc/cách chạy, không chỉ đổi số benchmark. Export mới sinh `SUBMISSION_DRAFT.md` và `submission_fields.json` theo phiên chạy; bản Word đang sửa được giữ nguyên. Các điều kiện chưa quan sát để trống rõ ràng.

## Mục 2 Demo video

Quay thật liên tục: thấy AIBox, dây nối, thao tác ngắt mạng trên box ngay trước demo, màn hình/log dễ đọc và âm thanh dịch hai chiều. Giữ ca lỗi, controls và recovery. Ghi mốc ngắt mạng, model/mic ready, lượt đầu mỗi chiều, controls và kết thúc. Thời lượng video khác thời lượng hội thoại đã loại model startup/pause.

`heard` chỉ xác nhận thực nghe output; nó không chấm chất lượng. Hash/timestamp không tự xác minh nội dung video. Giữ file gốc, xem lại toàn bộ, gắn timestamp thật và điền link có quyền cho giám khảo. Không ghép video PC với số đo AIBox thành cùng một phép thử.

## Mục 3 Solution package

**3.1 Files and access.** Gói có source, model thật, tokenizer/config, Piper sidecars, ARM64 wheels/lock, cài/chạy, sample input và README. Khoảng 8,27 GB trước results/venv. Commit Git không chứa mọi weights/file sửa; dùng cả manifest SHA-256. Brief cập nhật 29/10 yêu cầu repository nộp bài Private và quyền `saigonaihub` ngoài thành viên đội; nhãn Public trong template cũ không thay quy định này. Đợt này chưa thay/kiểm tra quyền repo.

**3.2 Architecture.** ASR/NMT/Piper nằm trong ranh giới AIBox, laptop điều khiển. Ghi PhoWhisper-small CT2 INT8, Whisper-small, NLLB-200-distilled-600M, hai voice Piper và phiên bản runtime thực. CPU pipeline và hai graph thử nghiệm SNPE DSP báo riêng. ONNX Runtime CPU wheel không có QNN EP. AI Hub/Device Cloud là công cụ phát triển ngoài runtime offline.

**3.3 Minimum requirements.** Tách cấu hình tham chiếu QCS8550/16 GB/Ubuntu 22.04 khỏi cấu hình thực đã thử. Có wheel Linux ARM64 cho CPython 3.10/3.12; NumPy/SciPy khác nhau theo Python. Không sao chép venv Windows sang Linux. Dự phòng 15 GB trống trên box là ước lượng của đội, không phải mức tối thiểu đã đo. Máy ít RAM hơn và driver/thiết bị âm thanh khác chưa được xác minh.

**3.4 Install and run.** `CHAY_CAMPUS.bat` → 1 Prepare → ngắt mạng box → 2 Benchmark → quay video/ngắt mạng quan sát được ngay trước 3 Demo → 5 Refresh → 6 Collect. Option 4 DSP riêng chỉ làm khi runtime phù hợp/còn thời gian. Chọn ID thật bằng `-Mic`/`-Speaker` nếu default sai; không sửa code. Nói lần lượt và chờ output. Giữ lỗi và dùng suite mới khi thử lại.

## Năm hàng kết quả

| Hàng | Evidence | Cách đọc và phần còn cần |
|---|---|---|
| Translation quality | 01_translation_quality.json, quality_review.csv, reference/ASR/translation, lỗi và WAV | Chấm input steady session_01; các session lặp dùng đo hiệu năng. Người song ngữ ghi reviewer/method/notes và accuracy/clarity/naturalness 1–5. Nghe input/output để đánh giá voice-to-voice; nếu chỉ đọc văn bản phải ghi rõ. Điểm không phải % accuracy; giữ ca lỗi và báo coverage. |
| Inference / response time | 02_inference_response_time.json, trace, mean/median/P95 và n | ASR/NMT/TTS riêng; response từ frame speech cuối đến waveform đầy đủ. Replay không playback không đo âm thanh tới tai. Warm-up tách riêng; báo số input/segment và phiên. |
| Model size | 03_model_size.json, file_sizes.jsonl và hash | Tách weights, config/tokenizer và installation scope. Không lấy ZIP/SDK làm model size. MB=10^6 bytes, GiB=2^30 bytes. |
| Peak memory | 04_peak_memory.json và raw measurements | RSS cây tiến trình lấy mẫu 100 ms; có thể đếm trùng shared pages/bỏ đỉnh ngắn; gồm nạp model và inference. VRAM không đo được giữ null. |
| Device operation & UX | 05_device_operation_ux.json, microphone records, events và video | Thời lượng/số lượt hai chiều, controls, gián đoạn/recovery và output thực nghe được. Replay/timer không thay hội thoại live. |

Mặc định 3 phiên, tối đa 10 input mỗi chiều/phiên và 4 warm-up/phiên: quy ước để vừa ca, không phải toàn hidden set hoặc số lượt BTC bắt buộc. `evidence_status.json` chỉ rõ phần thiếu.

## Hoàn thiện sau Collect

1. Nghe WAV/xem raw errors; giữ bản raw dự phòng. Chỉ sửa reviewer, method, accuracy, clarity, naturalness, notes trong `quality_review.csv`. Nếu dùng Excel, lưu CSV UTF-8, giữ nguyên ID và cột evidence.
2. Chạy `HOAN_THIEN_EVIDENCE.bat`, dán đường dẫn suite chứa `campus_context.json`. Công cụ kiểm tra checksum trước khi xuất, cho phép sửa riêng CSV review, rồi xuất lại năm JSON, Table 3 và bản nháp mục 1–4, kiểm tra checksum mới; không nạp model. Log gốc đã thay đổi sẽ bị chặn, không được xuất lại để hợp thức hóa.
3. Gắn video gốc bằng lệnh sau từ thư mục gói. Mọi đường dẫn/timestamp là mẫu, phải thay giá trị thật:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Finish-Evidence.ps1 -Suite 'D:\campus_results_...\results\evidence_...' -VideoFile 'D:\video\demo-goc.mp4' -NetworkSeconds 8 -DemoSeconds 15 -ConfirmUncut
```

4. Chuyển nội dung `SUBMISSION_DRAFT.md` và `TABLE_3.md` vào bản sao template, điền điều kiện/links. Kiểm tra quyền mở link và nộp `[TeamName]_Prototype Submission_V3.docx` hoặc `.pdf`. Brief đang lưu ghi hạn 13/11/2026 23:59; lịch mượn thiết bị tới 15/11 không tự chứng minh gia hạn nộp bài.

## Phạm vi kiểm tra Drive

`DRIVE_REVIEW_20261112.json` có danh mục các nhánh đã mở. Đã đọc bốn PDF KIMQ8550, các hướng dẫn chữ/README liên quan và template Google Docs gốc. `8. OS Images/Ubuntu/1.0.1` không có file hiển thị. Shortcut `7. Tài liệu KIMQ` trả 403, chưa đọc được đích. Video training và ZIP vision mới kiểm tra danh mục, chưa xem toàn video hoặc audit code archive; chúng không phải dependency của pipeline dịch. Không áp dụng QCS6490/v68, Qt/OpenCV/GStreamer hay build/flash OS vào gói QCS8550.

Nguồn thiết bị: [HSPTek](https://hsptek.com/vi/san-pham/aibox-8550/), [Drive](https://drive.google.com/drive/folders/1T3gATZM4R_zuMwJ2uCsuXLszh5It4sdg), [KIMQ8550 user guide](https://drive.google.com/file/d/1WWnapmoXo8myebtkOflyol7DK3WDXAgm/view). Brief/template và hash nguồn trong `protocol/`.
