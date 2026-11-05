# Đóng gói và đồng bộ — 03/11/2026

Source nhóm: `../DuoVoice/`. Bản nộp: thư mục chứa README này.
Giữ mô hình, tokenizer, dataset, tham số inference và evidence 31/10 nguyên trạng.

- Đồng bộ model lookup local cho Whisper/NLLB về source nhóm; giữ ID model trong log.
- Đồng bộ workflow AI Hub; SDK không được cài ghi `sdk_version=null`, không điền version giả.
- Bổ sung raw `device_outputs.npz` của cả 11 cấu hình mới nhất, kể cả gate không đạt.
- Giữ WAV 001 của đợt bounded playback cũ vì native interrupt 31/10 dùng làm đầu vào.
- Loại báo cáo trước đợt đo đầy đủ, module orphan và tiện ích Android không được gọi.
- Wheelhouse còn 70 package trong dependency closure; lock là requirement pip hợp lệ,
  có phiên bản và SHA-256, được installer dùng với `--require-hashes`.
- Preflight kiểm tra hash toàn gói và models, LFS pointer, dataset 722 file, syntax,
  launcher, `pip check` và khả năng giải dependency offline từ lock.
- Sửa nhận diện LFS pointer và thay model đã ghép bằng `os.replace` trực tiếp.
- README/số liệu chính trỏ đến đợt đầy đủ; giữ raw evidence bất biến.
- Repo nhóm ignore bản submission. Venv/cache/model đã ghép không đưa vào repo submission.

File bị đưa khỏi source và bản trước chỉnh sửa được lưu ngoài hai repo tại
`D:/IBINU/Contest/OneVoice_cleanup_backup_2026_11_03/`; danh sách ở `CLEANUP_INVENTORY.json`.



Kiểm tra launcher thực tế phát hiện và sửa LF/CRLF trên Windows; `.gitattributes`
giữ `*.bat text eol=crlf`. CLI/GUI trả lại đúng exit code của Python sau `pause`.
Test workflow không còn yêu cầu SDK cloud trong bộ cài runtime; boundary SDK được
cô lập trong test. Chờ khởi tạo reference ở test playback cho phép SciPy cold-load,
giữ nguyên các assertion cancellation. Thông tin Piper được đối chiếu trực tiếp
với wheel GPL-3.0-or-later và lưu license/metadata kèm gói.
