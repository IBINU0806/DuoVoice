# Benchmark và bằng chứng thực nghiệm

**Kết quả chính:** [đợt đầy đủ ngày 31/10/2026](../evidence/20261031/evidence_summary.json).
Ngày cập nhật tài liệu: **03/11/2026**. Raw evidence giữ nguyên byte/hash, gồm cả
gate không đạt, log lỗi và cảnh báo dataset. Số liệu này do nhóm ghi nhận, không
phải kết quả chấm chính thức hay hidden test của ban tổ chức.

Lượt tối ưu local **04/11/2026** có [báo cáo trước–sau](../docs/OPTIMIZATION_2026_11_04.md)
và [raw artifact](optimization_20261104/). Đây là thử nhỏ TTS/DSP và 4 WAV replay,
không thay thế đợt đánh giá đầy đủ 360 input bên dưới.

Lượt [mic và câu dài 04/11](../docs/LONG_SPEECH_2026_11_04.md) giữ riêng
[raw artifact](long_speech_20261104/): 5 WAV Việt thật, câu người dùng được tổng
hợp để chẩn đoán, thử giới hạn dịch và replay hai chiều. Không có phép đo độ chính
xác mic thật trong lượt này. Timing waveform của chế độ phát từng cụm có thể gồm
backpressure playback; không gộp với benchmark trước khi thay đổi cách phát.

Lượt [đối chiếu Brief/template và tối ưu source](../docs/PHASE3_REVIEW_AND_PLAN_2026_11_04.md)
có [raw riêng](phase3_review_20261104/): capture trước/sau, CPU thread sweep,
regression và model replay mới. Mốc 360 input bên dưới giữ nguyên build lịch sử.

## 1. Phân biệt các phép thử

| Phép thử | Bắt đầu từ đâu? | Có thể kết luận gì? |
| --- | --- | --- |
| Regression suite | Fixture và biên I/O được cô lập | Logic, validation, concurrency, cancellation, artifact integrity |
| Live-pipeline WAV replay | File nguồn thật, frame có pacing, model thật | Endpoint/queue/ASR/NMT/TTS và native playback nếu bật |
| Complete-file audio benchmark | Cả file audio, không qua capture endpoint | Thời gian inference từng công đoạn, lexical metrics |
| AI Hub profile | Một graph thành phần trên device cloud | Profile riêng của graph và cấu hình ghi trong manifest |
| Host decoder diagnostic | Hidden states của cloud + decoder trên PC | Thay đổi token/text khi nối decoder host |
| QDC/ADB inspection | Kết nối, property, file/hash thiết bị | Những quan sát phần cứng/file thực sự ghi lại |

Không gộp các hàng này thành một số E2E. Text input, cache replay và speech audio
không cùng workload. Output của model luôn được giữ riêng với reference.

## 2. Replay PC đầy đủ ngày 31/10

- Windows 11; CPU Intel Core Ultra 7 155H; RAM 16 GB; Python 3.12.
- 360 file nguồn: 180 Việt → Trung, 180 Trung → Việt.
- Sinh 387 segment; 387 segment bắt đầu native playback; TTS cache tắt.
- `passed=true`, không lỗi runtime đã ghi, 0 frame drop và 0 utterance bị từ chối.
- Thời gian wrapper ghi nhận: **2.550,266 s**; sampled process-tree peak RSS
  **5.522.812.928 byte ≈ 5,144 GiB**, lấy mẫu cấu hình 100 ms.

| Phép đo theo segment | Trung bình (ms) | P95 nearest-rank (ms) |
| --- | ---: | ---: |
| ASR | 2.281,76 | 3.089,02 |
| NMT | 896,06 | 1.541,03 |
| Piper TTS | 298,14 | 496,28 |
| Cuối lời nói → waveform | 3.985,27 | 5.438,00 |
| Cuối lời nói → bắt đầu phát theo driver | 4.605,46 | 6.259,32 |

`speech_end_to_waveform_ms` tính từ frame cuối được VAD xem là speech, gồm endpoint
waiting và queue wait khi replay theo thời gian thực. Không phải mốc phoneme do
người gán nhãn. `speech_end_to_playback_ms` dùng lịch driver/native output; không
đo thời điểm âm thanh thực tới tai. RSS lấy mẫu có thể bỏ lỡ peak giữa hai mẫu.

### Nhận dạng và đối chiếu nội dung

| Chiều | Input | Độ lỗi nhận dạng gộp corpus |
| --- | ---: | ---: |
| Việt → Trung | 180 | WER **18,6785%** |
| Trung → Việt | 180 | CER **18,6488%** |

WER/CER là lỗi ASR so với source reference; character similarity/exact translation
match chỉ là lexical diagnostics. Không chuyển chúng thành “độ chính xác dịch”.
Giữ cảnh báo lệch audio/reference, gồm VM-0383; không loại mẫu hoặc sửa reference
để làm đẹp kết quả. Chất lượng ngữ nghĩa cần người song ngữ đánh giá riêng.

### File cần đọc

| File/thư mục | Nội dung |
| --- | --- |
| [evidence_summary.json](../evidence/20261031/evidence_summary.json) | Tổng hợp PC/cloud, scope, gates |
| [suite_scope.json](../evidence/20261031/suite_scope.json) | Workload, data split, measurement policy |
| [pc_full_replay.json](../evidence/20261031/pc_full_replay.json) | Từng input, kết quả, backend, timing và failures |
| [pc_full_analysis.json](../evidence/20261031/pc_full_analysis.json) | Phân tích lexical/latency theo mẫu |
| [pc_full_replay_audio](../evidence/20261031/pc_full_replay_audio) | 387 WAV được sinh |
| [measurement.json](../evidence/20261031/pc_full_measurement/measurement.json) | RSS, runtime, source hash trước/sau và guard |
| [postrun_integrity.json](../evidence/20261031/postrun_integrity.json) | Hash và kiểm tra PCM output |
| [reference_integrity.json](../evidence/20261031/reference_integrity.json) | Kiểm tra reference trước/sau |
| [native_interrupt](../evidence/20261031/native_interrupt) | Thử ngắt native writer và ghi chú diễn giải |

Native interrupt vẫn phụ thuộc WAV
[`pipeline_final_bounded_verified_audio/001.wav`](pipeline_final_bounded_verified_audio/001.wav).
File này được giữ vì là input có hash của phép đo mới; báo cáo cũ không còn được
dùng làm số liệu chính. Smoke/preflight trong đợt 31/10 là một phần hồ sơ cùng đợt.

## 3. Qualcomm AI Hub

Thiết bị trong manifest: Samsung Galaxy S23, Snapdragon 8 Gen 2, Android 13.
**10 cấu hình chính: 5 PASS, 5 FAIL numerical gate**, thêm một ASR CPU control PASS.
Profile chỉ đo graph được ghi trong manifest, không bao gồm decoder/application E2E.

| Run / manifest | Precision | Target | Gate | Mean profile (ms) |
| --- | --- | --- | --- | ---: |
| [20261031_rerun_asr_cpu_fp32](../evidence/aihub_runs/20261031_rerun_asr_cpu_fp32/manifest.json) | FP32 | onnx_cpu | PASS | 2852.936 |
| [20261031_rerun_asr_fp32](../evidence/aihub_runs/20261031_rerun_asr_fp32/manifest.json) | FP32 | qnn_dlc | FAIL | 139.357 |
| [20261031_rerun_asr_int8](../evidence/aihub_runs/20261031_rerun_asr_int8/manifest.json) | INT8 | qnn_dlc | FAIL | 41.789 |
| [20261031_rerun_asr_w8a16](../evidence/aihub_runs/20261031_rerun_asr_w8a16/manifest.json) | W8A16 | qnn_dlc | PASS | 81.625 |
| [20261031_rerun_nmt_body_fp32](../evidence/aihub_runs/20261031_rerun_nmt_body_fp32/manifest.json) | FP32 | qnn_dlc | PASS | 6.822 |
| [20261031_rerun_nmt_body_int8](../evidence/aihub_runs/20261031_rerun_nmt_body_int8/manifest.json) | INT8 | qnn_dlc | FAIL | 5.731 |
| [20261031_rerun_nmt_body_w8a16](../evidence/aihub_runs/20261031_rerun_nmt_body_w8a16/manifest.json) | W8A16 | qnn_dlc | FAIL | 163.123 |
| [20261031_rerun_piper_vi_cpu](../evidence/aihub_runs/20261031_rerun_piper_vi_cpu/manifest.json) | FP32 | onnx_cpu | PASS | 107.735 |
| [20261031_rerun_piper_zh_cpu](../evidence/aihub_runs/20261031_rerun_piper_zh_cpu/manifest.json) | FP32 | onnx_cpu | PASS | 111.534 |
| [20261031_rerun_vocoder_vi_fp32](../evidence/aihub_runs/20261031_rerun_vocoder_vi_fp32/manifest.json) | FP32 | qnn_dlc | FAIL | 15.122 |
| [20261031_rerun_vocoder_vi_int8](../evidence/aihub_runs/20261031_rerun_vocoder_vi_int8/manifest.json) | INT8 | qnn_dlc | PASS | 18.523 |

Mỗi thư mục [aihub_runs](../evidence/aihub_runs) giữ manifest, raw profile và raw device outputs.
Tensor `.npz` dùng Git LFS; chạy `git lfs pull` trước khi phân tích.
Compiled/quantized model download lớn chỉ giữ ở máy phát triển và bị ignore;
manifest lưu job URL, artifact identity, data provenance, precision và stage status.

Đọc [host_decoder_measurements](../evidence/20261031/host_decoder_measurements) để xem
token comparison trên PC và [device_audio](../evidence/20261031/device_audio) để kiểm
tra output speech thành phần. ASR CPU control: 10/10 chuỗi token giống baseline;
ASR W8A16: 9/10; NMT body FP32: 20/20. Những kết quả này thuộc split nhỏ và
decoder host, không chứng minh điểm ASR/NMT toàn corpus trên điện thoại.

Full Piper CPU và vocoder segment là hai workload khác nhau. Vocoder segment
không bao gồm text frontend/encoder, không phải full-TTS NPU. FAIL vẫn được giữ
ngay cả khi cloud job compile/profile báo SUCCESS; numerical gate là điều kiện riêng.

## 4. Chạy lại trên máy hiện tại

Chạy từ thư mục gói, sau khi cài offline theo [hướng dẫn](../docs/INSTALL_OFFLINE_VI.md):

```powershell
# Smoke hai chiều có playback
.\myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 2 --playback --output .system_generated\run_new\replay.json
.\myenv\Scripts\python.exe benchmarks\analyze_replay.py --input .system_generated\run_new\replay.json --output .system_generated\run_new\analysis.json
# Toàn corpus Việt–Trung; dùng output mới, chạy lâu hơn
.\myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 180 --playback --output .system_generated\full_new\replay.json
# Complete-file inference một chiều
.\myenv\Scripts\python.exe benchmarks\run_audio_e2e_benchmark.py --pair vi-zh --limit 3 --output .system_generated\file_inference.json
```

Runner replay mặc định có pacing. `--fast` dùng backpressure để nạp file nhanh;
không dùng timing đó làm post-speech user latency. Không truyền `--playback` thì
chỉ sinh WAV, không có bằng chứng native output stream.

Đo wrapper RSS và chặn các Python socket API trong tiến trình con:

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:DUOVOICE_ALLOW_ONLINE_TTS = '0'
.\myenv\Scripts\python.exe benchmarks\measure_run.py --output-dir .system_generated\measured_new --deny-python-network -- myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 2 --playback --output .system_generated\measured_new_replay.json
```

Guard Python không bao phủ mọi native library/process và không thay thế ngắt mạng
vật lý. Thư mục wrapper phải mới/rỗng. Giữ file output, log và source hash để kiểm
tra source có thay đổi trong lúc đo hay không.

## 5. Kiểm tra sau dọn ngày 03/11

[validation_20261103](../evidence/validation_20261103) chứa replay thật hai chiều của source nhóm
sau dọn: 2 input, `passed=true`; không yêu cầu loa ở lần này. Đây là smoke test
khả năng chạy, không phải bộ thống kê thay thế 360 input. Regression suite source
ở mốc dọn: 88 test, OK, 1 test socket API bị skip trên Windows.

## 6. Bảo toàn và diễn giải evidence

Raw JSON có đường dẫn tuyệt đối của máy đo. Giữ nguyên để bảo toàn hash; khi đọc
trên máy khác, ánh xạ phần sau `DuoVoice/` sang thư mục `DuoVoice/` của checkout
hiện tại. Log/code test có thể chứa fixture nhưng runner đo thực không dùng output
giả. Giữ cả cảnh báo và cấu hình không đạt; không đổi ngưỡng sau khi xem kết quả.

Các báo cáo mô phỏng/superseded trước đợt đầy đủ đã được đưa khỏi source. Những
điểm chưa đo: microphone/acoustic duplex, hội thoại hai người, đánh giá ngữ nghĩa,
ngắt mạng vật lý và complete application E2E Snapdragon.
