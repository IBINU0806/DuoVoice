# DuoVoice — bản nộp OneVoice Phase 3

Gói bàn giao **finish-v1 — 13/11/2026** giữ nguyên runtime build
`duovoice-offline-20261109-0bed2653a`, model và cấu hình. Người vận hành xác nhận
model/cấu hình ngày 09/11 được dùng cho demo PC ngày 13/11; xem
[FINISH_V1.json](docs/FINISH_V1.json) và bản xác nhận trong evidence.

ZIP bàn giao mới: **DuoVoice_PC_Offline_finish_v1.zip**. Gói bổ sung công cụ
xuất báo cáo hiện hành, evidence AIBox ngày 12/11, benchmark/video reference PC
ngày 13/11 và bản Word đang điền. Video được cung cấp riêng trên Drive, không
chép vào Git. Bản Word `docs/Prototype_Submission_WORKING_20261113.docx` là bản
nháp giữ nguyên nội dung, cần cập nhật link ZIP/commit cuối trước khi nộp.

Evidence hiện hành: [evidence/README.md](evidence/README.md). Dữ liệu ngày 08/11
bên dưới là lịch sử, không phải phiên đo ngày 12–13/11. Commit `finish v1`
xác nhận gói bàn giao, không tự chứng nhận toàn bộ yêu cầu bài nộp đã hoàn tất.

Dịch giọng nói **Việt ⇄ Trung tự động theo từng lượt nói**, chạy local trên
Windows x64. Gói có model, dataset Việt–Trung và wheelhouse để cài dependency
offline. **Đồng bộ source ngày 09/11/2026**, gồm pipeline, công cụ đo 5 tiêu chí,
tests và bộ bằng chứng thực nghiệm 08/11 đã rà soát.

## 1. Chuẩn bị trước khi chạy

- Windows x64 và **CPython 3.12 x64 có Tcl/Tk**. Python là phần cần cài sẵn;
  wheelhouse không chứa bộ cài Python. Khi cài Python, chọn Tcl/Tk và Add Python to PATH.
- Cấu hình đã thử: Windows 11, Core Ultra 7 155H, RAM 16 GB; để ít nhất 12 GB
  đĩa trống. Đóng bớt app chiếm RAM, chuẩn bị mic/loa hoặc tai nghe.
- Đặt gói tại đường dẫn dễ tìm. Không chép venv từ máy khác; setup sẽ tạo môi
  trường riêng trong myenv. Đặt tên/vị trí gói trước khi chạy setup, không đổi sau đó.
- Nếu nhận gói qua Git LFS: tải đủ payload bằng git lfs pull khi còn mạng,
  rồi mới ngắt mạng. Nếu nhận thư mục đầy đủ, không cần chạy Git để mở app.

Mở PowerShell ngay tại thư mục này và kiểm tra:

~~~powershell
python --version
python -m tkinter
~~~

Python phải là **3.12.x**; cửa sổ Tk thử nghiệm phải mở được, sau đó đóng cửa sổ
đó. Nếu PATH đang trỏ Python khác, chọn đúng Python 3.12 trước khi chạy setup.

## 2. Cài một lần, sau đó mở app

Lần đầu:

~~~powershell
.\setup_offline.bat
~~~

Script tạo myenv, cài 70 dependency từ wheelhouse bằng lock có SHA-256, chạy
pip check, ghép NLLB từ transport parts và kiểm tra toàn vẹn. Không cần mạng nếu
đã có đủ payload. Việc kiểm tra hash model có thể mất thời gian; theo dõi console.

Khi báo thành công, mở app:

~~~powershell
.\run_offline.bat
~~~

Những lần sau chỉ cần chạy run_offline.bat. Không cần chạy lại setup hoặc cài
requirements.txt nếu môi trường đã hợp lệ. Launcher GUI/CLI của gói đều ép TTS offline.

## 3. Hội thoại Việt ⇄ Trung

1. Chọn **Mic** và **Loa**; bấm **Test Loa** để kiểm tra output.
2. Chờ model sẵn sàng; lần mở đầu có thể mất vài chục giây.
3. Giữ bật **Tự nhận Việt ⇄ Trung**, nhấn **BẮT ĐẦU HỘI THOẠI**.
4. Nói luân phiên, mỗi lượt một ngôn ngữ; ngừng một nhịp để app dịch và đọc.
5. Dùng **NGẮT PHÁT** để hủy lời đọc hoặc **DỪNG HỘI THOẠI** để dừng mic.
   Lịch sử có cuộn giữ toàn bộ nội dung.

Muốn cố định chiều: tắt tự nhận rồi chọn **Chiều thủ công / câu thử**.
Tab **Thử câu & dữ liệu** có câu mẫu và audio dataset: Test Audio chạy ASR/NMT/TTS;
Run Test Sentence bỏ qua ASR. Phát lại output không phải một lần suy luận mới.
Dùng tai nghe nếu tiếng loa lọt vào mic; không nói chồng nhau.

CLI tùy chọn:

~~~powershell
.\run_cli.bat --list-devices
.\run_cli.bat --pair auto
.\run_cli.bat --pair vi-zh
.\run_cli.bat --pair zh-vi
# Thay 21 bằng ID mic thực:
.\run_cli.bat --mic-device 21 --pair auto
~~~

## 4. Requirements và kiểm tra

| File | Mục đích |
| --- | --- |
| requirements-offline.lock.txt | Dùng cho setup offline: đủ dependency gián tiếp, phiên bản và SHA-256 |
| requirements.txt | Danh sách runtime chính đã kiểm thử; tham khảo/cài có mạng khi phát triển |
| requirements-qualcomm.txt | Tùy chọn AI Hub export/profile, không cần cho demo PC |

Không tự nâng dependency hoặc bỏ --require-hashes khi cài offline.
Không cần CUDA, Qualcomm SDK, token hoặc ADB để chạy GUI.

~~~powershell
# Kiểm tra toàn vẹn model/wheel/source và dependency:
.\verify_submission.bat
# Regression và hai voice TTS:
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe test_new_tts.py
~~~

[BUILD_INFO](docs/BUILD_INFO.json) ghi commit source, ngày đồng bộ và hash runtime.
[PACKAGE_MANIFEST](docs/PACKAGE_MANIFEST.json) liệt kê payload với SHA-256.
[Báo cáo kiểm tra ngày 09/11](docs/TEST_REPORT_2026_11_09.md) là dữ liệu lịch sử.
[Evidence index](evidence/README.md) phân biệt các phiên 08/11, AIBox 12/11 và
PC 13/11. Không chạy lại model khi đồng bộ gói này.

## 5. Khi gặp lỗi

| Hiện tượng | Cách làm |
| --- | --- |
| Python sai phiên bản / không tìm thấy Python | Cài CPython 3.12 x64, mở terminal mới và kiểm tra python --version |
| Thiếu init.tcl / Tkinter | Sửa bộ cài Python 3.12 để có Tcl/Tk; kiểm tra python -m tkinter |
| Thiếu module / venv báo đường dẫn cũ | Tạo lại venv bằng setup tại máy chạy; không chép myenv giữa máy |
| Git LFS pointer / sai hash | Tải lại payload gốc; không sửa manifest để bỏ qua lỗi |
| Thiếu NLLB đã ghép | Chạy .\myenv\Scripts\python.exe tools\prepare_models.py |
| Không có mic / không nghe output | Kiểm tra Mic/Loa, Test Loa, quyền mic và volume của Windows |
| GUI không phản hồi | Xem cache/diagnostics/gui_*.log; sau 10 giây thiếu heartbeat sẽ ghi stack cục bộ |
| overload / chờ lâu | Đóng bớt app chiếm RAM/CPU; thử cố định chiều để bỏ bước nhận ngôn ngữ |

## 6. Phạm vi và giới hạn

ASR chờ ngắt câu; NMT dịch đoạn rồi Piper phát từng cụm. Video PC ngày 13/11 dài
33:04,81; việc rà soát theo các mốc chưa xác nhận cảnh ngắt mạng bắt buộc.
Chưa xác nhận acoustic full-duplex hoặc toàn app E2E trên Snapdragon. Không có
voice cloning. ASR/dịch vẫn có thể sai nội dung.

Cải thiện nền quạt mới được thử trên noise mô phỏng vừa, chưa phải khử nhiễu
mạnh hoặc bảo đảm chất lượng mic thật. Corpus 08/11 có 349/360 input steady-state
thành công, 11 lỗi; timing trên 381 segment hợp lệ. Chất lượng là đánh giá AI
trên văn bản. Phiên mic giữ `partial_verification`: nghe loa, thao tác phục hồi
và thời lượng hội thoại chưa xác nhận. Không coi cả 5 tiêu chí là PASS.

- [Hướng dẫn cài offline chi tiết](docs/INSTALL_OFFLINE_VI.md)
- [Hướng dẫn lấy 5 log](docs/EVIDENCE_RUNBOOK_VI.md)
- [Bằng chứng và giới hạn](evidence/README.md)
- [Nguồn/giấy phép bên thứ ba](docs/THIRD_PARTY_NOTICES.md)
- [Checklist repo nộp riêng](docs/SUBMISSION_CHECKLIST.md)

Gói nộp giữ riêng với repo làm việc của nhóm. Lần push repo nhóm không bao gồm
model, wheelhouse hoặc thư mục gói này.
