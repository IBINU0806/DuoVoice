> Bản đồng bộ 05/11/2026: xem [báo cáo mới](../docs/TEST_REPORT_2026_11_05.md), [BUILD_INFO](../docs/BUILD_INFO.json) và raw evidence/validation_20261105. Số liệu 31/10 và các log dưới đây vẫn là bằng chứng lịch sử.

# Số liệu và bằng chứng — cập nhật 04/11/2026

Code gói được đồng bộ ngày 04/11; xem [kiểm tra gói mới](validation_20261104/)
và [báo cáo đồng bộ](../docs/TEST_REPORT_2026_11_04.md). Regression/replay mới là
smoke xác nhận build chạy, không thay thế kết quả 360 input lịch sử bên dưới.
Raw tối ưu source nhóm giữ riêng trong `../benchmarks/*_20261104/`.

Nguồn chính là [báo cáo đầy đủ ngày 31/10/2026](20261031/evidence_summary.json).
Giữ nguyên JSON, hash, WAV, raw profile, lần thử lỗi và cảnh báo của đợt này.
Các số liệu mô phỏng và báo cáo trước đợt đo đầy đủ đã được đưa khỏi source.

## Replay PC đầy đủ

360 đầu vào (180 mỗi chiều), 387 đoạn âm thanh được sinh và bắt đầu phát;
không drop frame, không từ chối utterance; `passed=true`. CPU Intel Core Ultra 7 155H.
RSS cực đại lấy mẫu của cây tiến trình: 5.144 GiB.

| Phép đo | Trung bình (ms) | P95 nearest-rank (ms) |
| --- | ---: | ---: |
| ASR | 2281.76 | 3089.02 |
| NMT | 896.06 | 1541.03 |
| TTS | 298.14 | 496.28 |
| Cuối lời nói → waveform | 3985.27 | 5438.00 |
| Cuối lời nói → playback | 4605.46 | 6259.32 |

WER tiếng Việt theo corpus: 18.6785%.
CER tiếng Trung theo corpus: 18.6488%.
Đây là độ lỗi nhận dạng so với reference, không phải điểm chất lượng dịch ngữ nghĩa.
Giữ cảnh báo lệch nội dung audio/reference, gồm VM-0383; không sửa reference theo prediction.

Đối chiếu [raw replay](20261031/pc_full_replay.json),
[phân tích từng mẫu](20261031/pc_full_analysis.json),
[387 WAV](20261031/pc_full_replay_audio),
[resource/network measurement](20261031/pc_full_measurement/measurement.json),
[kiểm tra toàn vẹn](20261031/postrun_integrity.json).

## Qualcomm AI Hub — thành phần riêng lẻ

10 cấu hình chính: 5 đạt, 5 không đạt gate số học; thêm một ASR CPU control đạt.
Encoder/vocoder chạy trên thiết bị cloud; decoder diagnostic chạy trên PC.

| Cấu hình | Gate số học | Mean profile (ms) |
| --- | --- | ---: |
| 20261031_rerun_asr_cpu_fp32 | PASS | 2852.936 |
| 20261031_rerun_asr_fp32 | FAIL | 139.357 |
| 20261031_rerun_asr_int8 | FAIL | 41.789 |
| 20261031_rerun_asr_w8a16 | PASS | 81.625 |
| 20261031_rerun_nmt_body_fp32 | PASS | 6.822 |
| 20261031_rerun_nmt_body_int8 | FAIL | 5.731 |
| 20261031_rerun_nmt_body_w8a16 | FAIL | 163.123 |
| 20261031_rerun_piper_vi_cpu | PASS | 107.735 |
| 20261031_rerun_piper_zh_cpu | PASS | 111.534 |
| 20261031_rerun_vocoder_vi_fp32 | FAIL | 15.122 |
| 20261031_rerun_vocoder_vi_int8 | PASS | 18.523 |

Đọc manifest/profile/raw output tại [aihub_runs](aihub_runs), cùng
[host decoder diagnostic](20261031/host_decoder_measurements) và
[device audio](20261031/device_audio). Giữ cả cấu hình không đạt.
Compiled model downloads không nằm trong gói nộp; job URL và hash được giữ trong manifest.

## Giới hạn và đường dẫn lịch sử

Playback đo lịch phát theo driver, chưa đo âm thanh tới tai. Replay không chứng minh
microphone full-duplex, hội thoại hai người, ngắt mạng vật lý hay E2E trên Snapdragon.
`passed` xác nhận pipeline chạy, không xác nhận mọi câu dịch đúng.
Raw evidence chứa đường dẫn tuyệt đối của máy đo; không sửa chúng vì sẽ đổi hash.
Trong gói hiện tại, ánh xạ `benchmarks/phase3_20261031/` → `20261031/` và
`benchmarks/aihub_runs/` → `aihub_runs/` tương đối từ tài liệu này.
WAV cũ `benchmarks/pipeline_final_bounded_verified_audio/001.wav` được giữ vì là đầu vào
của phép đo native interrupt ngày 31/10; đây là phụ thuộc cần thiết, không phải số liệu chính.
Smoke checks trong đợt 31/10 là preflight của cùng phép đo, không thay thế kết quả đầy đủ.
