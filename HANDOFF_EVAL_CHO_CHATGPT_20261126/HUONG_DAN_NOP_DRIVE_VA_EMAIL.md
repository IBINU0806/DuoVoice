# Hướng dẫn đẩy lên Google Drive & phản hồi Email BTC (Hạn 23h59 ngày 28/11/2026)

Thư mục Drive nộp bài của đội `C.T.L.B.T`:  
`https://drive.google.com/drive/folders/1FCYt78CEJ56uDNZszR_KCqrok6NdJKjG`

---

## 1. Những gì ĐÃ CÓ trên Drive (KHÔNG XÓA / KHÔNG GHI ĐÈ)

Giữ nguyên 9 tệp Giai đoạn 3 (`finish-v1`, trong `D:\IBINU\Contest\OneVoice\NOP_DRIVE_ONEVOICE_20261113\`) đang nằm trên Drive vì BTC đối chiếu mã SHA-256 và dùng cho Bước 2:
1. `C.T.L.B.T_Prototype Submission_V3.docx`
2. `DuoVoice_PC_Offline_finish_v1.zip`
3. `DuoVoice_Evidence_finish_v1.zip`
4. `DuoVoice_PC_Evidence_20261108_20261113.zip`
5. `DuoVoice_PC_Demo_20261113.mp4`
6. `benchmark_gui_1794549029.json`
7. `SECTION4_RESULTS_PC.txt`
8. `README_SUBMISSION.txt`
9. `SHA256SUMS.txt`

---

## 2. Gói Eval Mode trên Drive

Gói eval đã có trên Drive. [Mở thư mục DuoVoice Eval Mode](https://drive.google.com/drive/folders/1t0t1pmDu4cSGglwddtvNajY2YVN3WLGL).

- **Thư mục cục bộ:** `D:\IBINU\Contest\OneVoice\NOP_EVAL_ONEVOICE_20261126\` (~`2,76 GiB` / `2,96 GB`)

Bên trong thư mục này có **đúng 4 hạng mục nộp Bước 1** của BTC (không thêm file thừa để khớp `checksums.txt`):
1. `DuoVoice_CTLBT_Eval_Windows_x64.zip` (`2.918.120.893` byte) — Gói CLI Windows x64 có eval mode
2. `README_EVAL.md` — Thông tin đội, thiết bị, hệ điều hành, hướng dẫn chạy và kết quả tự kiểm thử
3. `checksums.txt` — SHA-256 của toàn bộ `367` tệp trong gói nộp Eval Mode
4. `manifest.csv` và thư mục `selftest_output/` (`STARTED`, `result.csv`, `log.txt`, `DONE`, và `360` WAV trong `selftest_output/audio/`)

Ngày 27/11, Drive hiển thị quyền **Bất kỳ ai có đường liên kết → Người xem** cho thư mục eval.

---

## 3. Xác nhận máy chấm và gửi hồ sơ

BTC yêu cầu đội nộp CLI thống nhất trước với BTC về máy chấm. Bản nháp trả lời trong luồng email gốc đã được lưu ngày 27/11, đề xuất Windows 11 x64, CPU tương đương Intel Core Ultra 7 155H, RAM 16 GB và khoảng 12 GB trống. Máy chấm được chốt sau khi BTC phản hồi.

1. **Hoàn thiện Bước 2:** Mở / đưa cho ChatGPT kiểm tra và điền đủ file `D:\IBINU\Contest\OneVoice\29_C.T.L.B.T_Round3_Form.xlsx` (đặc biệt các mục `High` ở 5 nhóm *Device, Model, Quality, Performance, Evidence* — nhớ điền link Drive/vị trí minh chứng rõ ràng).
2. **Hoàn tất các mục kiểm thử còn chờ xác nhận:**
   - Nghe thử 2–3 file trong `NOP_EVAL_ONEVOICE_20261126\selftest_output\audio\` (ví dụ `vi2zh_VM_0223.wav`, `zh2vi_VM_0223.wav`) để xác nhận trực tiếp bằng tai người song ngữ. Chạy gói trên máy Windows tương đương thứ hai đã ngắt mạng. Sau khi xác minh, cập nhật README và checksum theo kết quả thực tế.
3. **Trả lời trực tiếp vào luồng email của BTC trước 23h59 ngày 28/11/2026**, gồm:
   - Link trực tiếp tới thư mục `NOP_EVAL_ONEVOICE_20261126` trên Google Drive (đã bật quyền xem/tải), kèm đính kèm thêm bản nhỏ `README_EVAL.md`, `checksums.txt` (nếu muốn BGK đối chiếu nhanh ngay trong mail).
   - File `29_C.T.L.B.T_Round3_Form.xlsx` đã điền hoàn chỉnh (đính kèm mail và/hoặc đặt bản sao vào Drive chung `1FCYt78CEJ56uDNZszR_KCqrok6NdJKjG`).
