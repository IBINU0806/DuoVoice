# Kiểm tra đồng bộ gói — 09/11/2026

- Source: 206 test, OK, 13 skip.
- Gói nộp: 210 test, OK, 13 skip (thêm 4 test kiểm tra package).
- Skip: 12 test GUI do Tcl/Tk không khả dụng trong môi trường kiểm tra, 1 test socket.sendmsg không hỗ trợ trên Windows.
- tools/verify_package.py: PASS; inventory payload và 27 file model kiểm tra hash không có lỗi; cú pháp 103 file Python hợp lệ.
- pip check: PASS. Giải dependency offline từ wheelhouse bằng lock SHA-256 với pip install --dry-run --ignore-installed --no-index --require-hashes: PASS. Không thực hiện cài đặt mới.
- 109 file source dùng chung khớp hash với repo làm việc; launcher GUI/CLI, installer, lock, tools và test_package riêng của gói được giữ.
- Bộ evidence/20261108 được sao chép nguyên byte: 441 checksum khớp, không có file thiếu hoặc ngoài danh sách. Không sửa raw thành kết quả của lần chạy mới.

Source commit và hash đồng bộ nằm trong BUILD_INFO.json. Inventory cuối cùng ở PACKAGE_MANIFEST.json. Log kiểm tra nằm trong evidence/packaging_validation_20261109/.

Không chạy model, thử lại mic/loa, benchmark mới hoặc cài offline sạch trên máy khác trong lần đồng bộ này. Bộ bằng chứng 08/11 giữ một phiên corpus có lỗi (349/360 steady-state input thành công, 11 lỗi) và UX partial_verification; không coi toàn bộ 5 tiêu chí là PASS. Trải nghiệm nghe, ngắt/dừng/phục hồi và thời lượng hội thoại chưa xác nhận.
