# Kiểm tra và push repo nộp

Repo nộp: https://github.com/IBINU0806/OneVoice_DuoVoice_C.T.L.B.T_Submission
Repo làm việc: https://github.com/IBINU0806/OneVoice

Giữ hai lịch sử Git riêng. Repo làm việc ignore thư mục gói nộp. Runtime/tests/công cụ đo dùng chung được đối chiếu hash; launcher GUI/CLI riêng của gói ép offline và yêu cầu môi trường đã cài.

Trước khi commit:

1. Chạy test_system.py, tools/verify_package.py và kiểm tra checksum trong evidence/20261108.
2. Cập nhật BUILD_INFO.json và PACKAGE_MANIFEST.json cho payload thực tế.
3. Kiểm tra staged files không chứa venv, cache, private key/token hoặc NLLB nguyên khối. Model/transport parts/wheelhouse dùng LFS theo .gitattributes.
4. Ghi rõ một phiên benchmark có lỗi, điểm AI text-only và UX partial; không sửa raw log hoặc trạng thái để gọi tất cả PASS.
5. Commit và push nhánh main tới origin, không force push. Giữ quyền truy cập theo yêu cầu cuộc thi; push không tự thay đổi quyền repo.

Sau khi nhận gói trên máy khác, dùng Git LFS để tải payload nếu clone từ GitHub, rồi tạo venv mới bằng setup_offline.bat. Kiểm tra GUI, microphone và loa trên máy nhận; không chép venv từ máy phát triển. Xem README để biết giới hạn phép đo và điều kiện chưa xác minh.
