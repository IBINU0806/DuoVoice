# finish-v1 — 13/11/2026

Runtime build: `duovoice-offline-20261109-0bed2653a`. Model, tokenizer, cấu hình
và thư viện được giữ nguyên. Xác nhận model/cấu hình dùng cho demo ngày 13/11
được người vận hành cung cấp; không thay thế phép kiểm tra độc lập thư mục
`D:/duovoice/OneVoice_New`.

Gói đồng bộ `benchmarks/record_device_ux.py` từ source làm việc, thêm evidence
AIBox ngày 12/11, benchmark PC ngày 13/11, nguồn công cụ thu evidence và bản
Word đang điền. Giữ nguyên raw measurements, ca lỗi, model manifest và cấu hình.
Các nhận xét kiểm tra trước khi có xác nhận của người vận hành được giữ nguyên
dưới `historical_review/`; bản xác nhận mới nằm riêng trong
`evidence/20261113/pc_demo/OPERATOR_CONFIRMATION.json`.

Sửa verifier để tính đầy đủ dataset theo inventory/hash trong manifest. Không
yêu cầu file metadata `.DS_Store` vốn không được Git theo dõi. Test hồi quy xác
minh gói có đủ manifest vẫn qua khi không có metadata và vẫn bị từ chối khi
thiếu payload đã khai báo.

Sửa export phiên UX để chép cả file microphone records đã có hash và giữ đường
dẫn tương đối trong bản export. Test hồi quy kiểm tra đọc lại bản export và phát
hiện payload bị sửa. Không thay đổi phép đo gốc hoặc pipeline inference.

PC là đường inference CPU. Số liệu AIBox và profile DSP là phụ lục độc lập;
không gộp latency/RAM giữa các thiết bị. Bộ công cụ campus lưu trong evidence
là nguồn thu thập từ workspace gốc, không phải launcher của gói PC này.

Word trong docs là bản nháp. Các mục còn cần hoàn thiện gồm đánh giá chất lượng,
bằng chứng tắt kết nối mạng trong video, quyền truy cập Drive/GitHub và phép thử
cài mới trên máy khác. `finish-v1` không chuyển các mục chưa kiểm chứng thành PASS.

Nội dung ZIP được lập từ `docs/PACKAGE_MANIFEST.json`; không chứa `.git`, venv,
cache hay khóa riêng. Python 3.12 x64 có Tcl/Tk cần cài sẵn. Video nằm riêng trên
Drive, được tham chiếu bằng URL/SHA-256 trong `VIDEO_REFERENCE.json`.
