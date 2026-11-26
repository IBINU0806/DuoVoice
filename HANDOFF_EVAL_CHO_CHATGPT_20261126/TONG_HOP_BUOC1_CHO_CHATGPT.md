# Tổng hợp Bước 1 (Eval Mode) để ChatGPT kiểm tra lại & chuyển sang Bước 2

Ngày cập nhật: `2026-11-26 21:22+07:00`  
Đội: `C.T.L.B.T` — Dự án: `DuoVoice` (`vi2zh`, `zh2vi`)  
Thư mục nộp Bước 1 (chỉ chứa đúng 4 thành phần theo quy định BTC, không thêm file lạ):  
`D:\IBINU\Contest\OneVoice\NOP_EVAL_ONEVOICE_20261126\`

---

## 1. Phần ChatGPT đã chạy xong trên máy (KHÔNG cần chạy lại vòng 360 câu)

Dù cửa sổ chat ChatGPT bị `usage_limit_exceeded` ở lúc hiển thị `295/360` (`20:47:12+07:00`), hai tiến trình nền mà ChatGPT đã khởi chạy trên Windows vẫn hoàn tất đầy đủ:

1. **Đã chạy xong `360/360` mẫu tự kiểm thử qua `run_archive.py`** (kết thúc `20:48:49+07:00` theo `selftest_output/log.txt`):
   - Nguồn dữ liệu: `manifest.csv` (`360` dòng: `180` `vi2zh` + `180` `zh2vi`), WAV nguồn chuyển từ `data/Vie-Man dataset/Vie_voice` và `Man_voice` thành PCM16 mono `16 kHz`.
   - Kết quả `selftest_output/DONE`:
     `team=C.T.L.B.T total=360 ok=360 elapsed_s=1561.27`
   - Tổng thời gian xử lý cộng dồn của 360 câu (`duration_ms`): `1.431.690 ms` (`23,86` phút); cộng với ~`127,39 s` (`2,12` phút) nạp model đầu phiên trong `log.txt` cho tổng `elapsed_s = 1561,27 s` (`26,02` phút).
   - Toàn bộ `360/360` file WAV nằm trong `selftest_output/audio/`.

2. **Đóng gói xong `DuoVoice_CTLBT_Eval_Windows_x64.zip` (`2.918.120.893` byte ≈ `2,918 GB`, `35.438` entries)** với CPython `3.12.8` x64 offline (`Tk 8.6.15`):
   - Đối chiếu với `NOP_DRIVE_ONEVOICE_20261113\DuoVoice_PC_Offline_finish_v1.zip`: `0` file dùng chung bị sai khác (`config.py`, `pipeline.py`, `asr/`, `audio/`, `nmt/`, `tts/`, `ui/`), `27` file model/tokenizer/config khớp SHA-256 trong `docs/MODEL_MANIFEST.json`.
   - Phần bổ sung ngoài `python/`: chỉ có `eval_mode.py`, `models/hf/nllb-200-distilled-600M/pytorch_model.bin`, `run_demo.bat`, `run_eval.bat`.
   - `eval_mode.py` và `run_eval.bat` khớp byte-for-byte giữa `DuoVoice\`, `OneVoice_DuoVoice_C.T.L.B.T_Submission\` và bản bên trong ZIP.

3. **Các test đơn vị và edge-case ChatGPT đã chạy trong `.system_generated\eval_20261126\`:**
   - `pytest tests/test_eval_cli.py -v`: `3 passed` (kèm 1 warning quyền cache Windows).
   - Bộ test repo trong `suite.txt` (`213` test, `skipped=13`, `OK`) và `suite_main.txt` (`239` test trong `75,304 s`, `skipped=13`, `OK`).
   - Test corrupt WAV giữa 2 câu hợp lệ (`final_edge_console.txt`): kết quả `ok`, `error`, `ok` (không sinh WAV cho câu `error`).
   - Test dừng đột ngột & chạy lại (`check_resume.py`): bảo toàn WAV và CSV cũ, nối tiếp đến hết (`ok`, `error`, `ok`).
   - Test watchdog timeout 60 giây với worker mô phỏng bị treo (`check_timeout.py`): ghi `timeout` (không sinh WAV) và xử lý tiếp dòng kế tiếp (`unsupported`).

---

## 2. Phần đã rà soát, sửa bổ sung và xác minh lại sau khi ChatGPT dừng

### A. Sửa chuẩn hóa `README_EVAL.md` theo hướng dẫn BTC (EN + VI)
- Bản `README_EVAL.md` ChatGPT tạo trước đó viết thuần tiếng Việt, chưa có tên các trường bắt buộc theo template BTC (`Phase 3: Eval Mode Packaging Guide for Teams` / Google Doc `1E6L3Tt5b1hBmSCF874awEpDDcnjKPk2U`) và chưa ghi cụ thể model máy demo + phiên bản build Windows.
- Đã cập nhật `.system_generated\eval_20261126\verify_submission.py` và tái tạo `NOP_EVAL_ONEVOICE_20261126\README_EVAL.md` (`8.561` byte, UTF-8 không BOM, `LF`) gồm:
  - Chuẩn `# README_EVAL`, 5 trường đầu (`Team name`, `Registered language pair`, `Packaging format: cli`, `Device and operating system used in the demo video`, `Total time to process the full observe dataset (minutes), for judging schedule planning`), mục `## For CLI packages only` và mục `## Additional notes`.
  - Thông tin thiết bị & hệ điều hành chính xác từ hệ thống: `Acer Swift SFG14-73`, `Intel(R) Core(TM) Ultra 7 155H`, `16 GB RAM`, `Microsoft Windows 11 Home Single Language 26H2 (Build 26300.9974, 64-bit)`.
  - Bổ sung mục `### Bản khai theo mẫu tiếng Việt (Riêng cho gói CLI)` ngay dưới `## Additional notes` để đối chiếu trực tiếp với bản hướng dẫn tiếng Việt `1E6L3Tt5b1hBmSCF874awEpDDcnjKPk2U`.

### B. Đối chiếu toàn bộ định dạng kỹ thuật theo hướng dẫn BTC (`1E6L3Tt5b1hBmSCF874awEpDDcnjKPk2U`)
- Chạy lại `.system_generated\eval_20261126\verify_submission.py` (exit `0`), cập nhật `.system_generated\eval_20261126\final_verification.txt`:
  `{"rows": 360, "statuses": {"ok": 360}, "by_direction": {"vi2zh": {"ok": 180}, "zh2vi": {"ok": 180}}, "elapsed_s": 1561.27, "duration_ms": 1431690, "peak": 18599, "models": 27, "checksums": 367}`
- Kiểm tra độc lập toàn bộ `NOP_EVAL_ONEVOICE_20261126\checksums.txt`:
  - `367/367` dòng khớp SHA-256 với `367/367` file trong `NOP_EVAL_ONEVOICE_20261126\` (`0` thiếu, `0` thừa, `0` sai lệch, không BOM).
  - SHA-256 `DuoVoice_CTLBT_Eval_Windows_x64.zip`: `131a1da2acd8bd38f40c60892950c0c117af5a768ea4e4f3b228b478ce5fe863`
  - SHA-256 `README_EVAL.md`: `6172e639f0e890bbc528c5ab1a608825006b6152dbe70060a99a028603858759`
- Kiểm tra định dạng file trong `NOP_EVAL_ONEVOICE_20261126\`:
  - `manifest.csv`: UTF-8 không BOM, `LF`, header `id,audio,direction`, `360` dòng, `bad_cells=[]`, `bad_id_chars=[]`.
  - `selftest_output/result.csv`: UTF-8 không BOM, `LF`, header `id,status,output_text,message,duration_ms`, `360` dòng khớp đúng thứ tự `id` của `manifest.csv`, `bad_cells=[]`, `max_msg_len=0`, mọi `duration_ms` là số nguyên, `0` WAV thừa/thiếu.
  - `selftest_output/DONE`: `team=C.T.L.B.T total=360 ok=360 elapsed_s=1561.27\n` (1 dòng, `LF`).
  - `selftest_output/log.txt`: UTF-8 không BOM, `LF`, `723` dòng (`start/resume`, `load models`, 2 dòng/câu × 360 + tổng kết cuối).
  - `eval_mode.py` / `run_eval.bat` / portable `python/python312._pth`: không chứa đường dẫn tuyệt đối của máy phát triển; `run_eval.bat` không tham số thoát mã `2` kèm hướng dẫn.
- Kiểm tra trực tiếp trên `selftest_output/audio/` (thay vì chỉ kiểm tra trên `final edge output` như trước đó):
  - Toàn bộ `360/360` WAV là mono PCM16 `24 kHz`, không im lặng (`0,39 s`–`56,35 s`, tổng `928,08 s`), đỉnh `-10,55` đến `-4,92 dBFS` (đạt `<= -1 dBFS`), `torchaudio.functional.loudness` đạt `-23,00` đến `-22,98 LUFS`.
  - FFmpeg `ebur128` trực tiếp trên 2 mẫu cuối `vi2zh_VM_0223.wav` và `zh2vi_VM_0223.wav`: cả hai đạt `I: -22,9 LUFS` (true peak `-10,2 dBFS` và `-8,1 dBFS`).
  - WhisperASR offline trực tiếp trên 2 mẫu cuối trong `selftest_output/audio/` (`.system_generated\eval_20261126\selftest_speech_check.json`): `vi2zh_VM_0223` nhận đúng `zh` (`0,9987`), `zh2vi_VM_0223` nhận đúng `vi` (`0,9909`).
- Smoke-test `run_demo.bat` (khi chưa có `ovac_eval/input/manifest.csv`): GUI khởi chạy 6 giây không traceback (`poll_after_6s=None`, `stdout_len=0`, `stderr_len=0`), sau đó dừng sạch.
- Dọn thư mục tạm `.system_generated\Eval Test\` (`~4,66 GB` bản giải nén tạm của ZIP, do ổ `D:` bị đầy còn `0,01 MB`) giúp ổ `D:` còn trống `~4,72 GB`, không đụng tới `NOP_EVAL_ONEVOICE_20261126\`, `NOP_DRIVE_ONEVOICE_20261113\` hay log trong `.system_generated\eval_20261126\`.

---

## 3. Các điểm giữ minh bạch & lưu ý trước khi nộp

1. **Lặp từ NLLB ở `vi2zh_VM_1475`**: độ dài WAV `56,35 s`, `duration_ms = 48.457 ms` (`< 60.000 ms`, `status = ok`). Không sửa model để giữ đúng hành vi bản demo `finish-v1`.
2. **Kiểm thử trên máy Windows độc lập thứ hai**: chưa thực hiện lại lượt `360` câu trên một máy Windows sạch khác tắt hoàn toàn adapter mạng (đã nêu rõ trong `README_EVAL.md`).
3. **Nghe đối soát bằng tai người**: chủ yếu đã kiểm tra định lượng + WhisperASR; người biết song ngữ Việt–Trung có thể nghe lướt thêm vài WAV mẫu (`vi2zh_VM_0223.wav`, `zh2vi_VM_0223.wav`, `vi2zh_VM_1475.wav`) trước khi gửi nếu muốn yên tâm tuyệt đối.

---

## 4. Việc cần ChatGPT làm tiếp cho Bước 2

- Hoàn thiện **Bước 2** trên tệp `D:\IBINU\Contest\OneVoice\29_C.T.L.B.T_Round3_Form.xlsx` (29 dòng thông tin xác nhận/bổ sung, ưu tiên các mục `High` ở Section 1–5 và gắn link/vị trí minh chứng chính xác từ bộ hồ sơ Giai đoạn 3 + bộ Eval Mode vừa đóng gói).
- Hỗ trợ soạn nội dung email phản hồi gửi lại trực tiếp trên luồng email của BTC trước `23h59 ngày 28/11/2026`.
