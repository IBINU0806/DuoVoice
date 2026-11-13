# Chạy tại campus và lấy evidence Phase 3

Mở **CHAY_CAMPUS.bat** trong thư mục gói. Các bước còn cần người thực hiện là kết nối phần cứng, quay video thật và đánh giá chất lượng lời dịch. Source, lệnh đo và mẫu báo cáo đã chuẩn bị sẵn; không sửa code để đổi IP, Python hoặc ID mic.

ADB và hai DLL Windows đã có trong `bootstrap/windows/`; menu tự dùng khi PATH chưa có ADB. Giữ nguyên cả thư mục gói khi sao chép sang ổ khác.

Đối chiếu từng trường mục 1–3 và năm hàng kết quả tại [TEMPLATE_REVIEW_VI.md](TEMPLATE_REVIEW_VI.md). Luồng menu dùng console laptop qua USB ADB nên không cần HDMI; mic/loa cắm vào box. Sau Collect, chạy `HOAN_THIEN_EVIDENCE.bat` để xuất lại báo cáo và `SUBMISSION_DRAFT.md` sau khi chấm chất lượng. Gắn video gốc qua `Finish-Evidence.ps1` theo hướng dẫn đối chiếu.

## Trình tự tại chỗ

1. Cắm laptop với box bằng **USB-C truyền dữ liệu**, cắm mic/loa hoặc tai nghe vào **box**. Giữ nguồn box ổn định. Chọn **1 — Prepare**: tự chọn thiết bị ADB duy nhất, chép gói vào thư mục mới của đội, kiểm tra SHA-256, chọn Python 3.10/3.12 phù hợp, tạo venv offline, nạp thư viện âm thanh riêng và in danh sách mic/loa. Nếu có nhiều box, chạy Start-Campus.ps1 với `-Serial` thật.
2. Tắt Wi-Fi và rút Ethernet **trên box**. USB ADB vẫn điều khiển được. Chọn **2 — Benchmark**. Mặc định chạy 3 session độc lập, tối đa 10 input mỗi chiều/session, cộng 4 lượt warm-up/session. Đây là tập con phục vụ ca 3 giờ; không gọi là toàn corpus hoặc hidden test. Muốn đo rộng hơn phải cân nhắc thời gian còn lại. Runner dùng model thật, tắt online TTS/cache, ghi thời gian từng tầng, response time, RSS theo mẫu, output WAV, lỗi và trạng thái mạng.
3. Chọn **3 — Demo** để làm kịch bản khoảng 30 phút. **Bắt đầu video không cắt dựng**, cho thấy box và thao tác ngắt mạng ngay trước demo. Nếu mạng đã tắt từ benchmark, thực hiện lại thao tác ngắt có thể quan sát được trước lúc chạy demo; không thay đổi mạng giữa một phép đo. Nhấn Enter theo lời nhắc. Hai người nói luân phiên Việt/Trung theo SCENARIO_30_MIN_VI.md. Chỉ gõ `heard` khi thật sự nghe được output; gõ `interrupt`, `pause`, `resume`, `note ...` khi thực hiện/quan sát tương ứng; gõ `finish` sau khi hoàn thành. Bộ đếm thời gian không tự chứng nhận hội thoại hoàn thành. Trên console cần thấy transcript và bản dịch để video đọc được.
4. Có thể chọn **4 — DSP component profiles**: tự dùng bộ QAIRT mang theo trong process riêng, kiểm tra DSP, chạy hai DLC INT8 với `--use_dsp`, lưu SDK diagnostic log/CSV, thời gian graph và sampled RSS. Chỉ ghi pass DSP khi profile thực có runtime DSP/HTP và không có CPU fallback, đồng thời tensor parity đạt numerical screen. Toàn pipeline dịch vẫn là đường CPU; profile encoder/vocoder không được cộng thành latency ứng dụng hoặc gắn nhãn toàn app NPU.
5. Chọn **5 — Refresh reports**, rồi **6 — Collect**. Toàn bộ `results` được kéo về laptop, các suite có checksum được kiểm tra lại. Giữ bản trên box đến khi đã mở kiểm tra file trên laptop. Thư mục nhận có dạng `campus_results_YYYYMMDD_HHMMSS`.

Nếu dùng LAN/SSH, chỉ dùng để chuẩn bị và thu file. Lệnh đo offline cần USB ADB hoặc console tại box; không tắt kết nối SSH rồi mong terminal SSH tiếp tục tương tác được. Thay đổi kết nối bằng tham số, không sửa script:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-Campus.ps1 -Action Prepare -Transport ssh -DeviceHost IP_THAT -DeviceUser TAI_KHOAN_THAT -RemoteDirectory /data/duovoice_TEAM
# Sau đó chuyển sang USB ADB, giữ đúng RemoteDirectory:
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-Campus.ps1 -Transport adb -RemoteDirectory /data/duovoice_TEAM
```

Khi có nhiều mic/loa hoặc default không đúng, xem ID ở Prepare và truyền ID số:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-Campus.ps1 -Mic 2 -Speaker 1
```

Các ID trên chỉ minh họa; không dùng nguyên nếu không khớp danh sách trên box. Mic phải được PortAudio/ALSA nhận và hỗ trợ capture theo cấu hình ứng dụng; nếu driver phần cứng không có, giữ log preflight để kỹ thuật viên hỗ trợ. Gói không tự flash OS hoặc thay driver hệ thống.

## Đầu ra đúng Table 3

| Hàng trong template | File chính tự xuất | Phần quan sát thực còn cần |
|---|---|---|
| Translation quality | 01_translation_quality.json, quality_review.csv, input/output/error và WAV | Người song ngữ nghe/đọc rồi chấm accuracy, clarity, naturalness hoặc ghi nhận xét có căn cứ |
| Inference / response time | 02_inference_response_time.json; mean/median/P95, n, warm-up, ms và định nghĩa start/end | Không đổi software waveform latency thành thời điểm âm thanh tới tai |
| Model size | 03_model_size.json; inventory bytes/hash, weights, config/tokenizer, installation scope | Phân biệt dung lượng model với SDK/wheels/gói mang đi |
| Peak memory | 04_peak_memory.json; sampled process-tree RSS, interval và raw measurement | VRAM không đo được là null, không tự điền 0; không gộp RAM graph với RAM toàn app |
| Device operation & UX | 05_device_operation_ux.json; sự kiện thật, thời lượng, controls, gián đoạn/phục hồi và microphone records | Nghe output, thực hiện hội thoại và quay video thực tế |

`TABLE_3.md` là bản nháp để đưa vào Technical Submission. `evidence_status.json` cho biết còn thiếu gì. Năm JSON và ba session là quy ước thu thập của đội; BTC yêu cầu các nội dung trong Table 3 và log đo, không quy định đúng tên năm JSON hoặc bắt buộc ba lượt. Gói có bản sao nguyên brief/template và hash trong `protocol/`.

## Sau khi kéo kết quả về laptop

- Mở `TABLE_3.md`, năm JSON, stdout/stderr, waveform, network samples và `evidence_status.json`.
- Chấm `quality_review.csv`: chỉ điền reviewer, method, accuracy/clarity/naturalness (số nguyên 1–5 nếu dùng rubric này), notes. Không đổi prediction/reference/status, không bỏ ca lỗi. Ghi đúng người/phương pháp và giới hạn đánh giá; không suy ra chất lượng giọng đọc chỉ từ văn bản.
- Chạy lại export trên suite đã chấm. Có thể dùng Python laptop; export không nạp model:

```powershell
python .\source\DuoVoice\campus_8550\evidence.py export --suite 'DUONG_DAN_SUITE_DA_KEO_VE'
```

- Gắn video thật với timestamp quan sát được, ví dụ cú pháp (thay mọi giá trị mẫu):

```powershell
python .\source\DuoVoice\campus_8550\evidence.py video --suite 'DUONG_DAN_SUITE' --file 'DUONG_DAN_VIDEO_THAT.mp4' --network-seconds 8 --demo-seconds 15 --confirm-uncut
```

Lệnh lưu hash/tham chiếu video, không tự xác minh nội dung hay biến video cắt dựng thành hợp lệ. Giữ video nguyên bản và đưa link có quyền truy cập vào template. Benchmarks là evidence của máy thực chạy được ghi trong metadata; PC rehearsal, component DSP và pipeline CPU được báo riêng.

## Những điều chưa thể đảm bảo trước khi có box

Script đã chuẩn bị và có kiểm tra tự động, nhưng chỉ chạy trên box mới xác minh được ABI/thư viện, mic/loa và DSP driver/firmware thực tế. Nếu một gate lỗi, nó giữ log và dừng nhánh đó; không tự sửa số đo hoặc ghi CPU fallback thành kết quả NPU. Kết quả Phase 3 chỉ được hoàn thiện sau khi có phép đo offline thật, video không cắt dựng và review chất lượng.
