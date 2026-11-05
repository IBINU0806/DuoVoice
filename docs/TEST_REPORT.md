# Kiểm tra bàn giao — 03/11/2026 (Asia/Saigon)

| Kiểm tra | Kết quả |
| --- | --- |
| Source nhóm sau dọn | 88 test, OK, 1 skip |
| Bản nộp trên venv cài mới offline | 92 test, OK, 1 skip |
| Dependency | Cài đủ 70 package bằng `--no-index --require-hashes`; `pip check` đạt |
| Replay bản nộp | 4 WAV hai chiều, 4 đoạn speech, `passed=true`, đủ native playback |
| Model isolation | Replay dùng HF_HOME trống, model local, guard mạng Python; không ghi nhận network attempt |
| Source nhóm | Replay thật 2 WAV hai chiều, `passed=true` |
| GUI trên venv cài mới | Tạo widget, liệt kê thiết bị, warm-up model thật tới Ready và đóng thành công |
| Launcher Windows | `cmd.exe` chạy `--help` thành công; tham số sai trả đúng exit code 2 |
| Toàn vẹn evidence lịch sử | 621 file đối chiếu byte giữa source nhóm và bản nộp giống nhau |
| Git | Venv/cache/NLLB đã ghép bị ignore; payload lớn có thuộc tính LFS |

Log và replay mới: [validation_20261103](../evidence/validation_20261103/).
Số liệu chính vẫn là [đợt 360 đầu vào ngày 31/10](../evidence/README.md).
Replay nhỏ ngày 03/11 chỉ kiểm tra gói còn chạy được, không thay thế thống kê lớn.
Một test skip là `socket.sendmsg` không có trên Windows.

Lượt thử đầu đã phát hiện: launcher LF bị Windows đọc sai; launcher che exit code;
test cloud vô tình đòi SDK tùy chọn; timeout khởi tạo reference quá ngắn khi cold-load.
Các lỗi này đã được xử lý và suite cuối chạy tuần tự đạt như bảng trên.

Kiểm tra hash và offline dependency của gói bằng `verify_submission.bat` hoặc
`python tools/verify_package.py` sau cài đặt. `PACKAGE_MANIFEST.json` là inventory
SHA-256 của payload Git; `MODEL_MANIFEST.json` kiểm tra cả NLLB đã ghép cục bộ.

Chưa kiểm tra hội thoại qua microphone thực với hai người, chất lượng dịch song ngữ,
acoustic full-duplex, ngắt mạng vật lý hay application E2E trên Snapdragon trong
đợt dọn này. Không submit job cloud, không commit/push và không đổi quyền GitHub.
