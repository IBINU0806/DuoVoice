# Bằng chứng DuoVoice — 08/11/2026

Bộ [20261108](20261108/) được sao chép nguyên byte từ suite đã rà soát trong
repo làm việc. `20261108/checksums.sha256` bao phủ 441 file bằng chứng; bản thân
file checksum không nằm trong danh sách. Không chạy lại model khi đồng bộ gói.

| Tiêu chí | Kết quả và phạm vi |
|---|---|
| [Chất lượng](20261108/01_translation_quality.json) | 360 input steady-state; 349 thành công, 11 lỗi. Accuracy 3,306; clarity 3,914; naturalness 3,908 trên rubric 1–5. Reviewer AI tự khai trong CSV; chỉ chấm văn bản, không nghe audio hoặc thay thế hội đồng người thật. |
| [Timing](20261108/02_inference_response_time.json) | Một session, `complete_with_errors`, exit code 1. 381 segment hợp lệ/392 tổng; thêm 4 input warm-up. VAD-end → waveform mean 4.631,04 ms, median 4.234,00 ms, P95 7.094,00 ms. VAD-end → driver playback mean 4.758,82 ms, median 4.508,32 ms, P95 6.320,32 ms. Không phải acoustic onset. |
| [Dung lượng](20261108/03_model_size.json) | Weights 3.802.059.572 byte; resources 3.831.957.410 byte. 16.588.015.785 byte là toàn workspace lúc đo, không phải dung lượng bộ cài tối thiểu hoặc dung lượng gói hiện tại. |
| [Bộ nhớ](20261108/04_peak_memory.json) | Peak sampled process-tree RSS 4.486,574 MB (4,178 GiB), chu kỳ cấu hình 100 ms, 30.460 mẫu. Backend CPU; VRAM null. RSS có thể đếm trùng shared pages và bỏ lỡ peak ngắn. |
| [UX](20261108/05_device_operation_ux.json) | 7 lượt microphone (4 vi-zh, 3 zh-vi), playback callback 7/7; `partial_verification`, completed=false. Nghe loa, ngắt/dừng/phục hồi và thời lượng hội thoại chưa xác nhận. Cache một phần ở lượt 1, toàn bộ ở lượt 4; không gộp timing mic vào corpus tắt cache. |

Raw session, output WAV, CSV reviewer, measurement stdout/stderr, log GUI gốc,
diagnostic GUI đã đóng gói và lịch sử hiệu chỉnh đều nằm trong suite. Timestamp
từng lượt microphone không có trong raw nên để null. `application_lifecycle`
chỉ là thời gian mở/đóng GUI. `gui_session.json` ở root suite là phép thử từ văn
bản cũ; bằng chứng microphone thật nằm trong `ux_user_microphone/`.

Đường dẫn tuyệt đối và commit trong raw phản ánh máy/build lúc đo. Việc đóng gói
không sửa chúng thành đường dẫn hoặc kết quả của một lần chạy mới. Runtime dùng
chung được so hash khi đồng bộ; công cụ tổng hợp báo cáo đã được sửa sau phép đo.
Không gọi toàn bộ năm tiêu chí là PASS hoặc khẳng định hội thoại 30 phút.

Hướng dẫn tái lập: [runbook](../docs/EVIDENCE_RUNBOOK_VI.md).

## Tự kiểm thử OVAC Eval Mode — 26/11/2026

Bộ [eval_20261126](eval_20261126/README.md) lưu bản khai `README_EVAL.md`, `checksums.txt`,
`manifest.csv` và các bản ghi text từ lượt chạy tự kiểm thử `360/360 ok` (`STARTED`,
`DONE`, `result.csv`, `log.txt`, báo cáo kiểm tra âm lượng/WhisperASR). Gói ZIP cài đặt
`DuoVoice_CTLBT_Eval_Windows_x64.zip` (`2,918 GB`) và `360` tệp WAV đầu ra không đẩy lên GitHub;
toàn bộ bản đầy đủ được lưu trong `NOP_EVAL_ONEVOICE_20261126/` để nộp lên Google Drive.
