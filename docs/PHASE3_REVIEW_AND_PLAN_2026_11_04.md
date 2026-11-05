# Đối chiếu Phase 3 và kế hoạch tối ưu — 04/11/2026

Code trong báo cáo đã đồng bộ vào gói ngày 04/11. Trạng thái gói hiện tại nằm ở
[BUILD_INFO](BUILD_INFO.json) và [kiểm tra đồng bộ](TEST_REPORT_2026_11_04.md);
các ghi chú “chưa đồng bộ” bên dưới là trạng thái của lượt rà soát trước publish.

Phạm vi: source nhóm tại `DuoVoice/`, các entry point, audio/ASR/NMT/TTS/GUI,
runtime export/AI Hub, kiểm thử, benchmark và tài liệu vận hành. Mã sinh, venv,
weights, dữ liệu và log lịch sử là đầu vào/bằng chứng, không phải source cần sửa.
Trong lượt rà soát này chưa commit/push, thay quyền GitHub, submit cloud job hoặc
đồng bộ folder nộp. Việc đồng bộ/publish sau rà soát được mô tả ở README hiện hành.

Nguồn đối chiếu đã đọc đầy đủ:

- [Prototype Brief](reference/1V_P3_Prototype_Brief.pdf): 6 trang,
  bản Anh và Việt, cập nhật quyền GitHub ngày 29/10.
- [Prototype Submission Template](reference/%5BMAKE%20A%20COPY%20TO%20USE%5D%201V_P3_Prototype%20Submission_Template.docx):
  toàn bộ các phần, bảng và checklist cuối.

Raw phép đo mới: [phase3_review_20261104](../benchmarks/phase3_review_20261104/).
Phép đo này không thay thế thống kê đầy đủ 360 input ngày 31/10 và không phải
kết quả chính thức của BTC. Xem `source_inventory.json` để xác định file/hash của
source hiện hành; không trộn các lần build trong hồ sơ nộp.

## 1. Yêu cầu thực sự của cuộc thi

| Yêu cầu / nơi quy định | Tình trạng và việc cần làm |
| --- | --- |
| Chạy trên phần cứng thật; inference on-device, không API/cloud lúc demo — Brief §3, trang 2/5 | Runtime PC dùng model local đáp ứng hướng triển khai. PC thật được chấp nhận; Qualcomm/NPU không phải điều kiện bắt buộc. Cần bằng chứng ngắt mạng vật lý lúc demo. |
| Giao diện để BGK tự thao tác — Brief §3; template §3.4 | Có GUI và launcher. Đã thêm launcher offline riêng, chọn chiều CLI, và báo lỗi startup đúng exit code. |
| Ít nhất một cặp đăng ký; kịch bản khoảng 30 phút theo bối cảnh đề xuất — Brief §4; template §1 | Việt ↔ Trung có replay hai chiều; chưa có bằng chứng hoàn tất hội thoại hai người khoảng 30 phút. Việc đăng ký cặp ngôn ngữ không kiểm chứng được bằng source. |
| Video E2E không cắt dựng, có cảnh tắt mạng ngay trước chạy, log rõ — Brief §7.1; template §2 | Chưa tìm thấy video Phase 3 trong phạm vi file đã kiểm tra. Replay WAV hoặc Python socket guard không thay thế yêu cầu này. |
| Gói offline đủ models, dependencies, launcher và hướng dẫn — Brief §7.2/§8; template §3 | Bản submission trước có wheelhouse/model/installer và log cài offline. Source mới cần đóng gói, kiểm tra lại sau khi chốt build; lượt này không thay đổi folder nộp. |
| Benchmark thực đo offline kèm log/ảnh — Brief §7.3; template §4 | Giữ raw lịch sử và ghi raw mới. `network_disconnected_verified=false` vẫn phải được ghi đúng khi chưa có chứng cứ ngắt mạng vật lý. |
| Kiến trúc, device thật, yêu cầu tối thiểu, kết quả, giới hạn, roadmap — template §§1–4 | Đã có README/evidence/report. Cần hoàn thiện template bằng đúng build và kết quả nộp; ghi “Not measured” khi chưa đo. |
| Repository Private, chỉ nhóm và `saigonaihub` — Brief cập nhật 29/10, trang 1/4 và §8 | Brief mới được ưu tiên so với chữ “Public source repository” còn sót trong template §3.1. Chưa kiểm tra hay sửa quyền GitHub. |
| Document/video/package/results cùng build — checklist template | Mốc đầy đủ 31/10, kiểm tra package 03/11 và source phát triển 04/11 khác nhau. Không được dùng một số đo cũ để khẳng định build mới đã nghiệm thu toàn bộ. |

Brief ghi trọng số: chất lượng voice-to-voice **45%**, hiệu năng **20%**, tích hợp
và UX **20%**, hồ sơ **15%**. Hai tài liệu không đặt ngưỡng pass latency/RAM/WER
bằng con số; không bắt buộc voice cloning, full-duplex, 3 cặp ngôn ngữ hoặc NPU
trong Phase 3. Hạn nộp ghi trong bản Brief này là **13/11/2026, 23:59**.

## 2. Kế hoạch và phần đã thực hiện

| Ưu tiên | Vấn đề xác nhận được | Thay đổi thực hiện | Cách kiểm tra |
| --- | --- | --- | --- |
| P0 — bảo toàn lời nói | Đọc WAV trực tiếp dùng nội suy tuyến tính, khác đường mic/GUI, gây alias khi hạ sample rate | Dùng chung resampling có lọc chống alias trong `AudioPreprocessor` | Test tín hiệu ngoài dải, số sample; model thật trong CPU sweep và replay |
| P0 — audio dài | Transformers feature extractor chỉ nhận cửa sổ đầu; live buffer có thể vượt 30 s một frame | WAV dài được giải mã tuần tự theo cửa sổ tối đa 30 s; live chốt đúng 480.000 sample và giữ phần dư | Test 31 s, lỗi cửa sổ sau, 32 s frame 479 sample, block lớn và snapshot không bị ghi đè |
| P0 — thao tác hủy | Hủy trong ASR/NMT/TTS một cụm vẫn có thể phát lại; cleanup cũ có thể hủy lời đọc mới | Chụp context ngay khi bắt đầu GUI request; kiểm tra qua mọi stage và lúc enqueue; cleanup chỉ hủy context đang sở hữu | Test hủy ở từng stage và race với phản hồi mới, playback manager thật qua biên thiết bị cô lập |
| P1 — capture | `np.concatenate` sao chép toàn bộ utterance mỗi frame, chi phí tăng theo độ dài | Buffer cấp sẵn, append bằng slice; copy snapshot chỉ khi giao cho inference | Phép đo trước/sau cùng script, 7 lần mỗi độ dài; regression bảo toàn PCM |
| P1 — CPU | NMT đổi global Torch pool thành 16 luồng, cũng tác động Whisper Trung | Giới hạn pool NMT/Torch còn tối đa 8 sau sweep 4/8/16; giữ beam/model/precision | 3 vòng đổi thứ tự cấu hình, lưu mọi prediction; replay model thật với source mới |
| P1 — triển khai | External ONNX có thể khai báo payload ngắn hơn shape nhưng vẫn qua validator | Kiểm tra byte theo shape và storage precision, gồm BF16/FLOAT8/4-bit | Fixture ONNX thật: thiếu/dư byte, offset, scalar, packed low precision; không upload job |
| P1 — bằng chứng | Benchmark có thể đè file cũ hoặc coi transcript/speech rỗng là thành công | Từ chối output đã tồn tại trước nạp model; tạo file độc quyền; kiểm tra ASR/NMT/waveform; CLI validation trả lỗi | Test bảo toàn bytes cũ và output rỗng/NaN/im lặng/đa chiều |
| P1 — vận hành | CLI lỗi mở mic vẫn exit 0, chưa dọn khi warm-up hỏng; thiếu chọn chiều | Cleanup mọi nhánh startup, exit 1 khi lỗi/0 khi Ctrl+C; `--pair`; prompt đúng ngôn ngữ | Test worker/device lifecycle và entry point; không cần model/mic thật |
| P1 — offline/UX | Launcher phát triển có thể kế thừa tùy chọn online; GUI mô tả dịch đồng thời từng từ dù đang endpoint | Thêm `run_offline.bat`; sửa nhãn live đúng khả năng hiện hành | Chạy wrapper bằng `cmd.exe` trong path có khoảng trắng, kế thừa online=1, kiểm tra env và exit code |
| P1 — số liệu GUI | Record preset thiếu backend/cache; không phân biệt sinh speech mới với cache hit | Ghi backend, cache enabled và backend từng cụm cho GUI/live | Test cache WAV tạm thật, fresh/hit/mixed; không dùng reference thay prediction |

Các tối ưu TTS prewarm/threads/HPF, phát lời dịch từng cụm và giới hạn NMT từ lượt
trước được giữ lại. Xem [tối ưu TTS/DSP](OPTIMIZATION_2026_11_04.md) và
[mic/câu dài](LONG_SPEECH_2026_11_04.md). Không thay model, tải checkpoint mới,
thêm dependency runtime hoặc tự sửa prediction bằng câu mẫu/reference.

## 3. Số đo tối ưu cục bộ

### Gom audio và endpoint

Script `measure_capture.py` đo xử lý capture/endpoint với tín hiệu tổng hợp, không
chạy ASR model; 7 lần mỗi độ dài, median. `tracemalloc` bật trong cả hai lượt nên
thời gian gồm overhead đo, không phải độ trễ mic hay E2E.

| Speech tổng hợp | Median trước | Median sau |
| --- | ---: | ---: |
| Khoảng 10 s | 37,70 ms | 17,65 ms |
| 30 s | 330,99 ms | 54,23 ms |

Buffer cấp sẵn chiếm khoảng **1,92 MB** mỗi segmenter. Tracing bắt đầu sau khi
khởi tạo nên số allocation peak trong raw không bao gồm vùng cấp sẵn; không dùng
chúng để tuyên bố tổng RAM ứng dụng giảm. Baseline 30 s còn vượt thêm một frame
trước flush; bản mới chốt đúng cửa sổ. Cả hai nhận cùng chuỗi speech và silence.

### Torch CPU pool

Script `measure_threads.py`: model local thật, 3 vòng, xoay thứ tự 16/8/4,
warm-up riêng mỗi cấu hình. NMT Việt dùng câu dài người dùng cung cấp; NMT Trung
và ASR Trung dùng VM-0237. Không đo acoustic/noise hoặc corpus quality.

| Công việc | Median 4 threads | Median 8 threads | Median 16 threads |
| --- | ---: | ---: | ---: |
| NMT Việt → Trung | 1.760,85 ms | 1.478,62 ms | 1.444,49 ms |
| NMT Trung → Việt | 1.771,11 ms | 1.662,84 ms | 1.772,32 ms |
| ASR Trung | 3.211,33 ms | 2.317,84 ms | 2.938,56 ms |

Chọn 8 là cân bằng cho pool dùng chung, không phải khẳng định mọi tác vụ đều nhanh
hơn 16. Nội dung prediction giống nhau ở cả 27 lần đo. Tập nhỏ, timing có biến
động; một regression run ngắn ở process khác bị dừng trong thời gian sweep nên
không suy rộng chênh lệch thành mức tăng tốc chung. Không thay beam hoặc bật
INT8 NMT chỉ dựa trên cảm giác; thay model/quantization cần đánh giá chất lượng
song ngữ và workload rộng hơn.

## 4. Kiểm chứng và giới hạn

Regression sau tích hợp: **137 test, OK, 1 skip** (`socket.sendmsg` không có trên
Windows). Raw stdout/stderr và wrapper cuối nằm trong `regression_final/`. `pip check`
không có broken requirements; `app.py --help`, compile và `git diff --check`
được kiểm tra. Có rà soát độc lập và regression cho lỗi stale cleanup nói trên.

Replay cuối với model thật, cache tắt, frame có nhịp thời gian thực và native loa
được lưu riêng trong `replay_final.json`, 4 WAV output và
`replay_final_measurement/`: 4 input, 4 kết quả bắt đầu phát; `passed=true`, không
lỗi/drop/reject, wrapper exit 0 và source giữ nguyên trong lượt chạy. Wrapper
63,485 s; sampled process-tree peak RSS 5.599.543.296 byte. Trung bình ASR
2.190,86 ms, NMT 875,01 ms, TTS compute 210,07 ms; VAD-end tới bắt đầu phát theo
driver 4.317,32 ms. Đây là smoke nhỏ để xác nhận source chạy, không phải một bộ
kết quả 360 input mới hoặc mức tăng tốc E2E chung. Python network guard không
ghi nhận attempt, nhưng không chứng minh đã tắt Wi-Fi/mobile/Ethernet ở hệ điều
hành. Raw được sao chép nguyên byte, giữ đường dẫn output gốc; có manifest SHA256.

Giới hạn còn lại:

- Chia WAV trực tiếp ở mốc 30 s có thể cắt ngang từ. Đã giữ toàn bộ PCM, chưa có
  đánh giá độ chính xác long-form; hướng tiếp theo là timestamp/overlap và ghép
  kết quả sau khi có bản thu đích để kiểm chứng.
- TTS phát từng cụm giúp có lời đọc sớm, nhưng mỗi cụm còn mở stream native riêng.
  Không hạ buffer driver hoặc thay playback engine khi chưa đo underflow/gap trên
  thiết bị thật. Wall time ghép full WAV có thể gồm backpressure playback.
- Chưa có bằng chứng mic thật cải thiện WER, tiếng ồn nhà máy, acoustic full-duplex,
  ngữ nghĩa bản dịch hoặc hội thoại hai người khoảng 30 phút. ASR WER/CER không
  phải độ chính xác dịch ngữ nghĩa. AI Hub graph profile không phải phone E2E.

## 5. Ba bước tiếp theo trước field testing

1. **Chốt build và gói offline:** đóng gói source/models/wheels cùng manifest;
   cài lại trên môi trường sạch, chạy regression và replay đủ bộ, giữ tất cả lỗi
   và số liệu mới riêng với baseline. Thực hiện sau khi chọn bản cuối; folder
   submission hiện tại chưa được đồng bộ trong lượt sửa này.
2. **Kiểm tra chất lượng và demo thực:** hai người Việt/Trung chạy kịch bản nhà
   máy khoảng 30 phút, gồm phủ định, số/đơn vị, tên dây chuyền, câu dài, khoảng nghỉ
   và nhiễu nhẹ; người song ngữ đánh giá cả thành công và thất bại. Quay không cắt,
   cho thấy tắt mạng ngay trước chạy và timing rõ ràng.
3. **Hoàn thiện hồ sơ từ đúng bằng chứng:** điền template bằng build/device/video
   đó, ghi “Not measured” cho phần thiếu, tạo repo nộp Private và cấp quyền đúng
   tài khoản BTC; kiểm tra các link. Không tự nhận PC hoặc AI Hub là Snapdragon E2E.
