# Kiểm tra bản đồng bộ — 04/11/2026 (Asia/Saigon)

Code ứng dụng được đồng bộ từ repo nhóm, commit
`3497d137f` — `Optimize long speech runtime and document Phase 3 validation`.
Commit đầy đủ và hash từng file ở [BUILD_INFO](BUILD_INFO.json).
Gói submission chưa push; repo nhóm không chứa payload submission.

| Kiểm tra | Kết quả |
| --- | --- |
| Repo nhóm | 137 test, OK, 1 skip |
| Gói submission, venv offline hiện có | 141 test, OK, 1 skip |
| Code chép sang | Đối chiếu SHA-256 với source nhóm; giữ riêng installer/launcher/tools/test_package |
| Replay model thật trong gói | 4 WAV Việt ↔ Trung, 4 kết quả bắt đầu native playback, cache tắt, `passed=true` |
| Drop/error/reject | Không ghi nhận trong replay nhỏ |
| Dependency và payload | Kiểm tra bằng `tools/verify_package.py`: hash toàn payload/model, syntax, dataset, launcher, pip check và dry-run lock offline |
| Model/wheel/data | Giữ nguyên model manifest, 70 wheel và 722 file dataset; không tải model/dependency mới |
| Git payload | Submission bị ignore ở repo nhóm; code/docs riêng, model và wheel dùng LFS khi tạo repo nộp |

Raw mới ở [validation_20261104](../evidence/validation_20261104/): regression,
replay, WAV, phân tích và wrapper resource/network. Một test skip vì Windows
không có `socket.sendmsg`. Log kiểm tra payload ban đầu nằm trong `preflight/`;
sau khi thêm log vào inventory, lệnh verify được chạy lại trên manifest cuối.

Không cài mới venv trong lượt này. [Lần cài offline sạch 03/11](TEST_REPORT.md)
giữ nguyên là bằng chứng lịch sử, không biến thành kết quả cài mới cho build 04/11.
Launcher/installer offline và tools của gói được giữ lại; chỉ bổ sung launcher
`run_offline.bat`, các code/test mới và tài liệu thích hợp.

`prewarm_btc_cache.py` đã được đưa ra khỏi gói; dùng `prewarm_tts_cache.py`.
Manifest SHA-256 được tạo lại; `.gitattributes` giữ byte nguyên trạng, riêng `.bat`
luôn CRLF để tránh khác hash sau clone và lỗi launcher trên Windows.

Mốc benchmark đầy đủ vẫn là 360 input ngày 31/10, thuộc build lịch sử. Chưa đo lại
toàn bộ 360 input trên build này, chưa thử hội thoại mic thật hai người 30 phút,
acoustic full-duplex, chất lượng ngữ nghĩa hoặc E2E Snapdragon. Python network
guard không chứng minh đã ngắt mạng vật lý; cần video thực theo Brief trước nộp.
