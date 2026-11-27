# DuoVoice — cài đặt và sử dụng

Dịch giọng nói Việt ⇄ Trung trên Windows x64. App tự nhận ngôn ngữ theo từng
lượt nói, dịch bằng NLLB và đọc bằng Piper local. TTS trực tuyến tắt mặc định.

**Các lệnh dưới đây chạy tại thư mục DuoVoice.** Nếu bạn đang mở gói nộp có
setup_offline.bat và wheelhouse, dùng README của gói để cài offline.

## 1. Đã cài trước đó: mở app

~~~powershell
.\run_offline.bat
~~~

Chọn Mic/Loa → chờ model sẵn sàng → giữ bật **Tự nhận Việt ⇄ Trung** → nhấn
**BẮT ĐẦU HỘI THOẠI**. Nói từng lượt, ngừng một nhịp sau mỗi câu. Lần mở đầu
có thể mất vài chục giây; nút bắt đầu bị vô hiệu trong lúc nạp model là bình thường.

## 2. Cài mới source khi có mạng

Cần **Python 3.12 x64 có Tcl/Tk**, Windows x64, mic/loa, khoảng 12 GB đĩa trống.
Cấu hình tham chiếu đã thử: Windows 11, CPU Core Ultra 7 155H, RAM 16 GB.
Model chạy trên CPU; không cần CUDA hoặc Qualcomm SDK cho demo PC.

Kiểm tra python --version là 3.12.x. Nếu máy dùng Python khác làm mặc định,
thay lệnh tạo venv bằng py -3.12 -m venv myenv hoặc đường dẫn Python 3.12.

~~~powershell
python -m venv myenv
.\myenv\Scripts\python.exe -m pip install torch==2.11.0+cpu torchaudio==2.11.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\myenv\Scripts\python.exe -m pip install -r requirements.txt
.\myenv\Scripts\python.exe -m pip check
~~~

Không cần activate venv; gọi đúng Python trong myenv như trên. Hai bước cài
Torch CPU rồi requirements giúp giữ bản CPU đã kiểm thử. Tkinter thuộc bộ cài
Python, không cài được bằng pip install tkinter.

**Tiếp theo phải [tải đủ model](models/README.md)**. Requirements chỉ cài thư
viện. Runtime không tự tải model thiếu; đủ ASR/NMT và cả hai voice TTS mới báo sẵn sàng.

| Thành phần | Tài nguyên local |
| --- | --- |
| ASR Việt | models/ct2/phowhisper-small-int8 — PhoWhisper CTranslate2 INT8 |
| ASR Trung và nhận ngôn ngữ | models/hf/whisper-small |
| Dịch Việt ⇄ Trung | models/hf/nllb-200-distilled-600M |
| TTS Việt và Trung | models/tts — hai file Piper ONNX và hai sidecar .onnx.json |

## 3. Requirements nào dùng cho việc gì?

| File | Khi nào dùng |
| --- | --- |
| requirements.txt | Runtime PC đã ghim phiên bản: ASR, NMT, audio, TTS, ONNX và chẩn đoán |
| requirements-qualcomm.txt | Chỉ khi làm export/profile AI Hub; cài thêm trên runtime, cần mạng và credentials riêng |
| requirements-offline.lock.txt trong gói nộp | Đủ dependency gián tiếp và SHA-256; dùng qua setup_offline.bat và wheelhouse của gói |

Không cần nâng thư viện để dùng tính năng 05/11. Bộ đang kiểm thử gồm Torch
2.11.0 CPU, Transformers 5.15.0, NumPy 2.4.4, Piper 1.8.0; pip check phải không
báo xung đột. Không chép nguyên venv giữa máy hoặc đổi tên thư mục venv đã tạo.

## 4. Hội thoại và thử dữ liệu

- **Hội thoại trực tiếp:** tự nhận Việt/Trung mỗi lượt; không phải đổi chiều bằng tay.
- **Thủ công:** tắt tự nhận, chọn chiều ở **Chiều thủ công / câu thử**. Cách này
  bỏ bước phân loại ngôn ngữ, phù hợp nếu luôn nói cùng một tiếng.
- **NGẮT PHÁT:** hủy lời đọc đang/chờ phát. **DỪNG HỘI THOẠI:** dừng thu mic.
- **Thử câu & dữ liệu:** Test Audio chạy ASR → NMT → TTS; Run Test Sentence bắt
  đầu từ văn bản mẫu và bỏ qua ASR. Chiều câu thử độc lập với mic tự động.
- **Phát lại/Sao chép/Xuất log:** dùng kết quả đã có; phát lại không phải inference mới.

Dùng tai nghe nếu loa lọt vào mic. Không nói chồng nhau. App chia TTS thành cụm
sau khi dịch xong đoạn; lịch sử cuộn giữ toàn bộ câu dù preview chỉ có hai dòng.

CLI tùy chọn:

~~~powershell
.\run_cli.bat --help
.\run_cli.bat --list-devices
.\run_cli.bat --pair auto
.\run_cli.bat --pair vi-zh
.\run_cli.bat --pair zh-vi
# Chọn ID mic thực trên máy, ví dụ:
.\run_cli.bat --mic-device 21 --pair auto
~~~

21 chỉ là ví dụ. Ctrl+C dừng CLI. Beamforming, --aec-delay-ms và --barge-in là
tùy chọn cho fixture đã đo/hiệu chuẩn; không cần bật với mic laptop thông thường.

CLI chế độ chấm tự động OVAC (Bước 1 Giai đoạn 3, chạy hoàn toàn offline trên CPU):

~~~powershell
.\run_eval.bat "<thu_muc_input>" "<thu_muc_output_rieng>"
~~~

Tải ZIP CLI Windows x64 và kết quả tự kiểm thử từ [thư mục DuoVoice Eval Mode](https://drive.google.com/drive/folders/1t0t1pmDu4cSGglwddtvNajY2YVN3WLGL). Giải nén ZIP rồi chạy lệnh trên.

Xem chi tiết khai báo, hash đối chiếu và kết quả tự kiểm thử 360 mẫu tại
[eval_20261126](evidence/eval_20261126/README.md) và [ghi chú 26/11](docs/RELEASE_2026_11_26.md).

## 5. Offline

Sau khi có dependency và model, dùng run_offline.bat: launcher đặt
HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1, DUOVOICE_ALLOW_ONLINE_TTS=0.
run_gui.bat là launcher phát triển; Edge TTS chỉ được phép khi bạn chủ động đặt
DUOVOICE_ALLOW_ONLINE_TTS=1. SAPI chỉ dùng khi máy có voice đúng tiếng.

Cache speech ở cache/speech_v2; record cho biết backend/cache của từng cụm.
Warm-up TTS không phát loa và không ghi cache. Không coi cache hit là thời gian
sinh giọng mới khi báo cáo hiệu năng.

## 6. Kiểm tra sau cài hoặc sửa source

~~~powershell
.\myenv\Scripts\python.exe -m pip check
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe test_new_tts.py
~~~

GUI tests cần Tcl/Tk và desktop; có thể skip với lý do rõ nếu môi trường thiếu
GUI. Unit test không thay thế phép thử mic/loa thực.

Replay model thật, không mở mic (chưa bật loa nếu không truyền --playback):

~~~powershell
.\myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 2 --output .system_generated\smoke_20261105\replay.json
~~~

Dùng output mới mỗi lần. Để lấy đủ bằng chứng chất lượng dịch, thời gian,
dung lượng model, peak memory và UX, làm theo
[hướng dẫn 5 log từ đầu đến cuối](docs/EVIDENCE_RUNBOOK_VI.md).
Kết quả benchmark cũ đã dọn khỏi source. Bộ [bằng chứng 08/11](evidence/README.md)
giữ riêng một phiên có lỗi và phép thử microphone; không trộn hai workload này.

## 7. Xử lý lỗi

| Hiện tượng | Cách làm |
| --- | --- |
| Thiếu module / sai phiên bản | Gọi đúng Python trong myenv, cài requirements và chạy pip check |
| Thiếu Tcl/Tk / init.tcl | Chạy .\myenv\Scripts\python.exe -m tkinter; sửa bộ cài Python 3.12 để có Tcl/Tk |
| Venv báo thiếu Python ở đường dẫn cũ | Tạo lại môi trường từ đúng Python 3.12; không chép venv từ máy khác |
| Không tới trạng thái sẵn sàng | Xem console, đối chiếu [cấu trúc model](models/README.md), đủ tokenizer và hai voice Piper |
| Mic không có tín hiệu | Chọn Mic, kiểm tra quyền microphone Windows và mức input; thử --list-devices |
| Không nghe được | Chọn Loa, Test Loa, kiểm tra volume và thiết bị có bị app khác chiếm không |
| GUI đứng / không bấm được | Xem cache/diagnostics/gui_*.log; thiếu heartbeat 10 giây sẽ ghi stack cục bộ, không ghi audio/transcript |
| Chậm / overload | Đóng bớt app chiếm RAM/CPU; thử chiều thủ công; xem drop/queue trước khi trích latency |
| Nền máy quá lớn / nhận sai | Đưa mic gần người nói hơn, giảm nguồn ồn; thay đổi 05/11 mới cải thiện ngắt câu trong nền vừa, chưa khử ồn lớn |

## 8. Giới hạn và tài liệu kỹ thuật

Chưa kiểm chứng acoustic full-duplex, hội thoại 30 phút hoặc toàn app E2E trên
Snapdragon. ASR/dịch có thể sai từ/số/phủ định; nói từng lượt một ngôn ngữ.
Giọng đọc và dịch ngữ nghĩa cần đánh giá riêng. Không có voice cloning.

- [Kiến trúc và giới hạn](PIPELINE_ASSESSMENT.md)
- [Model, nguồn và giấy phép](models/README.md)
- [Mục lục tài liệu](docs/README.md)
- [Hướng dẫn lấy 5 log](docs/EVIDENCE_RUNBOOK_VI.md)

Workflow Qualcomm nằm trong runtime và run_qualcomm_workflow.py; chỉ chạy khi
thực hiện export/profile thật. Không cần SDK, token hoặc ADB để mở GUI PC.
