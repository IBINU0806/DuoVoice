# OneVoice / DuoVoice

Ứng dụng dịch giọng nói **Việt ⇄ Trung** trên Windows. Nói từng lượt bằng một
trong hai ngôn ngữ; app tự nhận ngôn ngữ, dịch và đọc bằng giọng tương ứng.
Model chạy trên máy, TTS trực tuyến tắt mặc định.

Bản cập nhật **05/11/2026** bổ sung hội thoại tự động, giao diện hội thoại riêng,
sửa lỗi đơ GUI do chờ khóa và cải thiện ngắt câu khi có nền quạt/máy lạnh vừa.

## 1. Chọn đúng bản

| Bạn có gì? | Làm tiếp |
| --- | --- |
| Đã có DuoVoice/myenv và đủ model | Mở PowerShell tại DuoVoice, chạy .\run_offline.bat |
| Vừa clone repo này | Làm theo mục 2 bên dưới |
| Nhận gói OneVoice_DuoVoice_C.T.L.B.T_Submission có model và wheelhouse | Đọc README trong gói; chạy setup_offline.bat một lần, rồi run_offline.bat |

Repo GitHub này là **source làm việc của nhóm**. Gói nộp được đồng bộ riêng trên
máy; model, wheelhouse, venv và cache của gói nộp không được push vào repo này.

## 2. Cài mới từ GitHub

Chuẩn bị **Windows x64, Python 3.12 x64 có Tcl/Tk, Git**, mic và loa/tai nghe.
Cấu hình đã thử: Windows 11, Core Ultra 7 155H, RAM 16 GB. Nên để ít nhất 12 GB
đĩa trống và đóng bớt ứng dụng chiếm nhiều RAM trước khi nạp model.

Mở PowerShell. Lệnh python --version cần hiện **3.12.x**; nếu có nhiều Python,
dùng đúng đường dẫn Python 3.12 hoặc py -3.12 cho lệnh tạo venv.

~~~powershell
git clone https://github.com/IBINU0806/OneVoice.git
cd OneVoice\DuoVoice
python -m venv myenv
.\myenv\Scripts\python.exe -m pip install torch==2.11.0+cpu torchaudio==2.11.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\myenv\Scripts\python.exe -m pip install -r requirements.txt
.\myenv\Scripts\python.exe -m pip check
~~~

Sau đó làm theo [hướng dẫn tải model](DuoVoice/models/README.md), rồi chạy:

~~~powershell
.\run_offline.bat
~~~

**Requirements không chứa model.** Lần cài dependency/tải model cần mạng; sau
khi chuẩn bị đủ tài nguyên, run_offline.bat chạy GUI với online TTS bị tắt.
Qualcomm SDK không cần cho demo PC. Git LFS chỉ cần nếu tải raw tensor benchmark
đang lưu bằng LFS; nó không tự tải các model runtime đã được ignore.

## 3. Bắt đầu hội thoại

1. Chọn **Mic** và **Loa**; dùng **Test Loa** để kiểm tra thiết bị.
2. Chờ model sẵn sàng. Lần đầu có thể mất vài chục giây tùy máy.
3. Giữ bật **Tự nhận Việt ⇄ Trung**, nhấn **BẮT ĐẦU HỘI THOẠI**.
4. Hai người nói luân phiên; ngừng một nhịp sau mỗi câu để app dịch và đọc.
5. Dùng **NGẮT PHÁT** để hủy lời đọc. Câu đầy đủ nằm trong lịch sử có cuộn.

Tab **Thử câu & dữ liệu** dùng để thử câu mẫu/audio dataset. Muốn cố định chiều
mic, tắt tự nhận rồi chọn **Chiều thủ công / câu thử**. Dùng tai nghe khi tiếng
loa bị mic thu ngược lại.

CLI tùy chọn, chạy từ DuoVoice:

~~~powershell
.\run_cli.bat --list-devices
.\run_cli.bat --pair auto
# Cố định chiều khi cần:
.\run_cli.bat --pair vi-zh
.\run_cli.bat --pair zh-vi
~~~

## 4. Khi gặp lỗi

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| Thiếu thư viện | Dùng Python trong myenv, cài requirements rồi chạy -m pip check |
| Can't find a usable init.tcl / thiếu Tkinter | Chạy myenv\Scripts\python.exe -m tkinter; sửa cài đặt Python 3.12 để có Tcl/Tk, không chép venv từ máy khác |
| Không tới trạng thái sẵn sàng | Kiểm tra model/tokenizer theo [cấu trúc model](DuoVoice/models/README.md); runtime không tự tải model thiếu |
| Không có tiếng mic | Chọn đúng Mic, kiểm tra quyền microphone và mức âm lượng Windows |
| Không nghe lời dịch | Chọn Loa, bấm Test Loa; kiểm tra đủ hai voice Piper |
| Cả cửa sổ không phản hồi | Xem log mới nhất trong DuoVoice/cache/diagnostics; sau 10 giây thiếu heartbeat, app ghi stack các luồng |
| overload / xử lý quá chậm | Đóng bớt ứng dụng, kiểm tra RAM trống; chọn chiều thủ công để bỏ bước nhận ngôn ngữ nếu cần |

## 5. Kiểm tra và giới hạn

Từ DuoVoice:

~~~powershell
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe -m pip check
~~~

Kiểm tra source ngày 05/11: **173 test, OK, 1 skip trên Windows**. Probe model
thật xác nhận định tuyến tự động và sinh speech; tiếng quạt mô phỏng vừa có
ngắt câu tốt hơn. Chưa lặp lại phép thử mic/quạt thật hoặc đo lại toàn corpus.

Đây là dịch theo lượt sau khi ngắt câu. ASR/dịch vẫn có thể sai từ, số hoặc ý;
tiếng ồn lớn và hai người nói chồng chưa được giải quyết. Chưa xác nhận acoustic
full-duplex, voice cloning hoặc toàn app E2E trên Snapdragon.

Số liệu đầy đủ **31/10** là baseline lịch sử riêng: 360 WAV, 387 segment, mean
cuối lời nói → waveform 3.985 ms, → driver playback 4.605 ms, peak RSS lấy mẫu
5,144 GiB. Không dùng số đo này làm kết quả của build tự nhận ngôn ngữ mới.

## Tài liệu thêm

- [Hướng dẫn ứng dụng và requirements](DuoVoice/README.md)
- [Model và tải một lần](DuoVoice/models/README.md)
- [Hội thoại tự nhận Việt–Trung](DuoVoice/docs/CONVERSATION_UPGRADE_2026_11_05.md)
- [Lỗi đơ GUI và tiếng ồn nền](DuoVoice/docs/FREEZE_NOISE_2026_11_05.md)
- [Benchmark và bằng chứng gốc](DuoVoice/benchmarks/README.md)
- [Kiến trúc, giới hạn và giấy phép](DuoVoice/PIPELINE_ASSESSMENT.md)
- [Tài liệu cuộc thi](Word/README.md)
