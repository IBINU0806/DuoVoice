# Hồ sơ tự kiểm thử OVAC Eval Mode — 26/11/2026

Thư mục này lưu các tệp văn bản/log nhẹ của gói **Bước 1 — Eval Mode** (bản đầy đủ gồm `DuoVoice_CTLBT_Eval_Windows_x64.zip` dung lượng `2.918.120.893` byte và `360` tệp WAV trong `selftest_output/audio/` được nộp qua Google Drive trong [NOP_EVAL_ONEVOICE_20261126](https://drive.google.com/drive/folders/1t0t1pmDu4cSGglwddtvNajY2YVN3WLGL)).

## Thành phần lưu tại repo
- `README_EVAL.md` — bản khai chuẩn mẫu Bước 4 (`SHA-256: 92d10c29f036f4f311d6fa8193ca6149127236c1440be7a21169738d116e2062`).
- `checksums.txt` — bảng SHA-256 cho toàn bộ `367` tệp trong gói nộp Drive (`0` thiếu/thừa/mismatch).
- `manifest.csv` — `360` câu đầu vào (`180` `vi2zh` + `180` `zh2vi`).
- `selftest_output/STARTED`, `selftest_output/DONE`, `selftest_output/log.txt`, `selftest_output/result.csv` — `360/360 ok`, `elapsed_s=1561.27` (`26,02` phút), tổng `duration_ms=1431690` (`23,86` phút).
- `verification/final_verification.txt` & `verification/selftest_speech_check.json` — kiểm tra định dạng, WAV loudness (`-23,00` đến `-22,98 LUFS` trên `360/360` WAV), FFmpeg `ebur128` (`-22,9 LUFS` trên `VM_0223`) và WhisperASR offline (`zh` / `vi`).

## Giới hạn được ghi nhận rõ
- Mẫu `vi2zh_VM_1475` có hiện tượng lặp từ từ NLLB (`56,35 s`, `48.457 ms < 60s`, `status=ok`), giữ nguyên để khớp mô hình bản demo `finish-v1`.
- Lượt tự kiểm thử chạy trên bản ZIP giải nén mới tại máy phát triển với biến môi trường tắt tải mạng; chưa chạy lại trên một máy Windows thứ hai tắt hoàn toàn card mạng và chưa có người biết song ngữ nghe đối soát trực tiếp toàn bộ WAV đầu ra.
