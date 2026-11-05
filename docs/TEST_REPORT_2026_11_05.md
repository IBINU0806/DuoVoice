# Kiểm tra bản đồng bộ 05/11/2026

Gói: OneVoice_DuoVoice_C.T.L.B.T_Submission. Source từ repo nhóm OneVoice;
commit và hash chính xác ghi ở BUILD_INFO.json. Môi trường kiểm tra: Windows
x64, CPython 3.12.8, Torch 2.11.0 CPU, Transformers 5.15.0, NumPy 2.4.4.

## Nội dung đồng bộ

- 95 file Python cùng hai requirements và hai báo cáo mới: **99 file kiểm tra
  byte/SHA-256 giống source**. Bao gồm hội thoại tự nhận Việt–Trung, TTS, sửa
  deadlock GUI, watchdog và ngắt câu dưới nền quạt vừa.
- Giữ launcher/installer offline, tools, bốn test đóng gói, model, dataset,
  wheelhouse và raw evidence cũ. Không chép venv/cache từ source.
- README và hướng dẫn cài của gói được viết riêng cho người nhận bản offline.
- Các file bị thay được lưu dự phòng ở máy phát triển ngoài gói nộp.

## Kết quả

| Kiểm tra | Kết quả |
| --- | --- |
| Toàn bộ test source | 173 test, OK, 1 skip |
| Toàn bộ test bản nộp | 177 test, OK, 1 skip |
| pip check ở cả hai môi trường | Không có dependency hỏng |
| Offline install dry-run, bỏ qua package đã cài | Đọc đủ 70 wheel với --no-index và --require-hashes, thành công |
| Replay model thật trong bản nộp | 4 lượt auto xen kẽ + 2 lượt manual, đúng hướng 6/6, sinh 6 WAV Piper hợp lệ |
| Drop/reject trong replay | 0 frame drop, 0 utterance reject; không lỗi pipeline |
| Preflight toàn vẹn | PASS: inventory, 27 file model, syntax Python, pip check và dry-run offline |

Skip chung: socket.sendmsg không có trên Windows. GUI test đã chạy với Tcl/Tk
8.6 có sẵn được trỏ bằng biến môi trường trong process kiểm tra; không đổi bộ
cài hệ thống. Máy nhận gói cần CPython 3.12 đầy đủ Tcl/Tk như README.

Replay dùng WAV dataset chạy theo nhịp thời gian thực qua đường capture/endpoint,
cache TTS tắt; không thu microphone hoặc phát loa vật lý. Đây là kiểm tra routing,
runtime và dạng sóng, không phải điểm chất lượng dịch hoặc nghiệm thu duplex.

## Bằng chứng và kiểm tra toàn vẹn

Raw của đợt này ở evidence/validation_20261105: source/submission regression,
dry-run requirements, auto_replay.json/log, 6 WAV và code_sync.json. Thư mục
noise_robustness chứa bản sao phép đo tổng hợp trước khi đồng bộ; phạm vi và
giới hạn ở FREEZE_NOISE_2026_11_05.md. Script trong evidence là snapshot phép đo,
không phải launcher cài đặt.

PACKAGE_MANIFEST.json cập nhật hash source/tài liệu/evidence mới; các hash
model/dataset/wheel có sẵn được giữ nguyên rồi tools/verify_package.py đối chiếu
payload thực, kiểm tra syntax và dry-run dependency. Kết quả PASS được lưu tại
evidence/validation_20261105/package_verification.log; sau khi ghi commit, các
hash metadata thay đổi được kiểm tra lại riêng. Mọi hash payload model/data/wheel
cũ được giữ nguyên.

## Giới hạn

Không lặp lại cài môi trường sạch ngày 05/11; lần cài sạch 03/11 là bằng chứng
lịch sử. Không ngắt mạng vật lý, không lặp lại bộ 360 WAV, thử mic/quạt thật,
hội thoại 30 phút hoặc Snapdragon E2E. ASR/dịch vẫn có thể sai nội dung; bản
noise mới cải thiện ngắt câu trong nền mô phỏng vừa, không khử nhiễu lớn.
