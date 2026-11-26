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

## 2. Những gì CẦN TẢI LÊN DRIVE MỚI cho Bước 1 (Gói Eval Mode)

Mở thư mục Drive `1FCYt78CEJ56uDNZszR_KCqrok6NdJKjG`, tạo hoặc kéo thẳng thư mục sau vào để tách biệt gọn gàng khỏi 9 file cũ:

- **Thư mục cần upload:** `D:\IBINU\Contest\OneVoice\NOP_EVAL_ONEVOICE_20261126\` (~`2,76 GiB` / `2,96 GB`)

Bên trong thư mục này có **đúng 4 hạng mục nộp Bước 1** của BTC (không thêm file thừa để khớp `checksums.txt`):
1. `DuoVoice_CTLBT_Eval_Windows_x64.zip` (`2.918.120.893` byte) — Gói CLI Windows x64 có eval mode
2. `README_EVAL.md` — Thông tin đội, thiết bị, hệ điều hành, hướng dẫn chạy và kết quả tự kiểm thử
3. `checksums.txt` — SHA-256 của toàn bộ `367` tệp trong gói nộp Eval Mode
4. `manifest.csv` và thư mục `selftest_output/` (`STARTED`, `result.csv`, `log.txt`, `DONE`, và `360` WAV trong `selftest_output/audio/`)

> **Lưu ý:** KHÔNG cần upload thư mục `HANDOFF_EVAL_CHO_CHATGPT_20261126\` hay `.system_generated\`. Sau khi upload `NOP_EVAL_ONEVOICE_20261126\` lên Drive, kiểm tra lại quyền chia sẻ ("Anyone with the link" Viewer hoặc chia sẻ cho email BGK/BTC) để BGK xem và tải được không lỗi quyền truy cập.

---

## 3. Phần CHƯA XONG trước khi bấm gửi Email trả lời BTC (Bước 2)

1. **Hoàn thiện Bước 2:** Mở / đưa cho ChatGPT kiểm tra và điền đủ file `D:\IBINU\Contest\OneVoice\29_C.T.L.B.T_Round3_Form.xlsx` (đặc biệt các mục `High` ở 5 nhóm *Device, Model, Quality, Performance, Evidence* — nhớ điền link Drive/vị trí minh chứng rõ ràng).
2. **(Khuyên làm nhanh nếu có thể):**
   - Nghe thử 2–3 file trong `NOP_EVAL_ONEVOICE_20261126\selftest_output\audio\` (ví dụ `vi2zh_VM_0223.wav`, `zh2vi_VM_0223.wav`) để xác nhận trực tiếp bằng tai người song ngữ (nếu ổn, có thể bỏ câu "chưa nghe bằng tai người" khỏi `README_EVAL.md` rồi chạy lại `verify_submission.py` cập nhật `checksums.txt` trước khi upload Drive; nếu giữ nguyên không sửa cũng hợp lệ vì đã ghi minh bạch).
3. **Trả lời trực tiếp vào luồng email của BTC trước 23h59 ngày 28/11/2026**, gồm:
   - Link trực tiếp tới thư mục `NOP_EVAL_ONEVOICE_20261126` trên Google Drive (đã bật quyền xem/tải), kèm đính kèm thêm bản nhỏ `README_EVAL.md`, `checksums.txt` (nếu muốn BGK đối chiếu nhanh ngay trong mail).
   - File `29_C.T.L.B.T_Round3_Form.xlsx` đã điền hoàn chỉnh (đính kèm mail và/hoặc đặt bản sao vào Drive chung `1FCYt78CEJ56uDNZszR_KCqrok6NdJKjG`).
