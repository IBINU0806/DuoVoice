# OneVoice / DuoVoice

**DuoVoice** là nguyên mẫu dịch giọng nói Việt ↔ Trung: thu tiếng nói, nhận dạng,
dịch văn bản và phát lời dịch trên máy tính. Đây là **repository làm việc của nhóm**,
chứa mã nguồn, bộ kiểm thử, dữ liệu thử và bằng chứng thực nghiệm hiện hành.

Ứng dụng đã chạy trên Windows x64 với Python 3.12 và model local. Nhánh Qualcomm
hiện có phép đo từng thành phần trên AI Hub; chưa có toàn ứng dụng chạy E2E trên
Snapdragon. Acoustic full-duplex, hội thoại hai người và chất lượng dịch ngữ nghĩa
cần được đánh giá riêng.

Source cập nhật **04/11/2026** đã tối ưu buffer mic/câu dài, resampling ASR,
phát TTS từng cụm, hủy phản hồi và cấu hình CPU. Có launcher `run_offline.bat`,
CLI chọn chiều `--pair vi-zh|zh-vi`, và log phân biệt TTS mới với cache.
Regression hiện tại: **137 test, OK, 1 skip**; smoke model thật hai chiều:
**4/4 kết quả đã bắt đầu phát**, không lỗi/drop. Xem
[kế hoạch, số đo và phạm vi kiểm chứng](DuoVoice/docs/PHASE3_REVIEW_AND_PLAN_2026_11_04.md).

Folder `OneVoice_Submission_2026_11_02/` được đồng bộ riêng để chuẩn bị bản nộp,
giữ model/wheelhouse/installer offline; folder này bị ignore và không được push
cùng repository làm việc của nhóm. Số đo đầy đủ 31/10 bên dưới thuộc build lịch sử.

## Đọc tài liệu theo nhu cầu

| Nhu cầu | Tài liệu |
| --- | --- |
| Cài đặt, chạy GUI/CLI, cấu hình, xử lý lỗi | [Hướng dẫn ứng dụng](DuoVoice/README.md) |
| Tải model thật và chuẩn bị chạy offline | [Model và tokenizer](DuoVoice/models/README.md) |
| Số liệu đầy đủ và raw evidence | [Benchmark](DuoVoice/benchmarks/README.md) |
| Đối chiếu yêu cầu Phase 3 và tối ưu local mới | [Kế hoạch và kết quả rà soát](DuoVoice/docs/PHASE3_REVIEW_AND_PLAN_2026_11_04.md) |
| Kiến trúc, giới hạn duplex/voice cloning | [Đánh giá kỹ thuật](DuoVoice/PIPELINE_ASSESSMENT.md) |
| Demo, báo cáo dọn source, tài liệu phát triển | [Mục lục tài liệu](DuoVoice/docs/README.md) |
| Tài liệu gốc của cuộc thi và các giai đoạn | [Word](Word/README.md) |

## Hệ thống hoạt động thế nào?

```mermaid
flowchart LR
    Input[Microphone hoặc WAV thật] --> Capture[Capture và tiền xử lý]
    Capture --> VAD[Phát hiện lời nói và ngắt câu]
    VAD --> Queue[Hàng đợi utterance có giới hạn]
    Queue --> ASR[PhoWhisper / Whisper]
    ASR --> NMT[NLLB-200]
    NMT --> TTS[Piper TTS local]
    TTS --> Player[Native playback worker]
    Player --> Speaker[Loa / tai nghe]
    Player -. PCM reference và thời gian driver .-> Capture
```

- **Việt → Trung:** PhoWhisper-small/CTranslate2 INT8 → NLLB → Piper Huayan.
- **Trung → Việt:** Whisper-small/PyTorch → NLLB → Piper Vais1000.
- Capture, inference và playback dùng worker riêng. Cặp ngôn ngữ được giữ cùng
  utterance; đổi chiều không sửa ngôn ngữ của câu đang xử lý.
- ASR chờ endpoint, NMT dịch đoạn đã nhận dạng; TTS phát từng cụm khi sẵn sàng
  và giữ một waveform đầy đủ để xuất. Chưa phải dịch đồng thời từng token.
  Hàng đợi đầy sẽ báo drop/overload thay vì hứa xử lý vô hạn.
- Kết quả đến từ model. Reference của dataset dùng để đối chiếu, không thay prediction.
- TTS trực tuyến tắt mặc định. Sau khi cài dependency và tải model, runtime có thể
  dùng tài nguyên local; việc tải ban đầu và AI Hub cần mạng.

## Chạy nhanh trên Windows

Cập nhật local 04/11: [xử lý mic và phát câu dài](DuoVoice/docs/LONG_SPEECH_2026_11_04.md).
Phép thử mới có phạm vi nhỏ; bộ số liệu đầy đủ 31/10 bên dưới vẫn là mốc lịch sử.

Chuẩn bị Python 3.12 x64, Git, microphone/loa và khoảng 16 GB RAM trên máy thử.
Model weights không nằm trong repo làm việc; phải tải một lần theo hướng dẫn model.

```powershell
git clone https://github.com/IBINU0806/OneVoice.git
cd OneVoice
git lfs install
git lfs pull
cd DuoVoice
python -m venv myenv
.\myenv\Scripts\python.exe -m pip install torch==2.11.0+cpu torchaudio==2.11.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\myenv\Scripts\python.exe -m pip install -r requirements.txt
.\myenv\Scripts\python.exe -m pip check
```

Tiếp theo, [tải ASR/NMT/Piper](DuoVoice/models/README.md), rồi chạy:

```powershell
.\run_gui.bat
# GUI dùng chế độ offline rõ ràng
.\run_offline.bat
# Hoặc CLI
.\run_cli.bat --list-devices
.\run_cli.bat --mic-device 21 --pair vi-zh
# Chiều ngược lại: --pair zh-vi
```

`21` chỉ là ví dụ; chọn ID thiết bị thực trên máy bạn. Trong GUI, chọn Mic/Loa,
chờ model báo Ready, nhấn **START LIVE TRANSLATION** và nói theo chiều đã chọn.
Dùng **ĐẢO CHIỀU** để đổi Việt–Trung; phần Quick Test cho phép thử audio dataset
hoặc nhập văn bản. Xem [hướng dẫn chi tiết](DuoVoice/README.md#4-sử-dụng-gui).

## Số liệu hiện hành

Đợt đo đầy đủ **31/10/2026**, CPU Intel Core Ultra 7 155H, Windows 11, RAM 16 GB:
**360 WAV đầu vào** (180 mỗi chiều), **387 đoạn speech** được sinh và bắt đầu phát;
TTS cache tắt, không drop frame, không từ chối utterance, `passed=true`.

| Phép đo theo segment | Trung bình (ms) | P95 nearest-rank (ms) |
| --- | ---: | ---: |
| ASR | 2.281,76 | 3.089,02 |
| NMT | 896,06 | 1.541,03 |
| Piper TTS | 298,14 | 496,28 |
| Cuối lời nói → waveform | 3.985,27 | 5.438,00 |
| Cuối lời nói → bắt đầu phát theo driver | 4.605,46 | 6.259,32 |

RSS cực đại lấy mẫu của cây tiến trình: **5,144 GiB**. WER tiếng Việt theo corpus:
**18,6785%**; CER tiếng Trung: **18,6488%**. Đây là độ lỗi nhận dạng so với reference,
không phải điểm chất lượng dịch. Cảnh báo lệch audio/reference được giữ nguyên.

Qualcomm AI Hub có **10 cấu hình chính: 5 đạt, 5 không đạt gate số học**, cùng một
ASR CPU control đạt. Đây là profile encoder/vocoder riêng; decoder diagnostic chạy
trên PC. Không cộng latency thành phần để gọi là độ trễ toàn pipeline trên điện thoại.

[Bảng Qualcomm, định nghĩa phép đo và raw evidence](DuoVoice/benchmarks/README.md).
Replay nhỏ ngày 03/11 chỉ kiểm tra khả năng chạy sau dọn source, không thay thế
thống kê 360 đầu vào. Bộ test source ở mốc dọn 03/11: **88 test, OK, 1 skip trên Windows**.

## Kiểm thử

Chạy từ `DuoVoice/`:

```powershell
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe test_new_tts.py
.\myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 2 --playback --output .system_generated\smoke\replay.json
```

Unit test cô lập biên model/device; replay mới là kiểm tra chạy model thật. Playback
thành công xác nhận output tới native audio stream, không đo âm thanh tại tai người nghe.

## Cấu trúc repository

```text
OneVoice/
├── README.md
├── DuoVoice/
│   ├── app.py, pipeline.py, config.py
│   ├── asr/, audio/, nmt/, tts/, ui/
│   ├── runtime/              # Export và AI Hub component workflow
│   ├── benchmarks/           # Runner, phân tích và evidence hiện hành
│   ├── tests/                # Regression suite
│   ├── data/                 # Dataset gốc và sample audio được sử dụng
│   ├── models/               # Hướng dẫn; weights tải cục bộ và bị ignore
│   └── docs/
└── Word/                     # Tài liệu cuộc thi và báo cáo theo giai đoạn
```

Model weights, compiled download, venv, cache, khóa/token và cấu hình IDE cá nhân
được loại khỏi Git. Raw tensor của các phép đo hiện hành dùng Git LFS; `git lfs pull`
cần thiết khi muốn đọc hoặc tái phân tích các tensor đó.

## Quy trình làm việc của nhóm

1. Tạo branch cho thay đổi, giữ metadata và reference dataset nguyên trạng.
2. Chạy `test_system.py`; thay runtime thì chạy thêm replay thật hai chiều khi có model.
3. Lưu phép đo mới vào thư mục/output mới. Không ghi đè raw evidence 31/10, đổi gate
   sau khi xem kết quả hay sửa reference theo prediction.
4. Đối chiếu `git diff --cached` trước commit. Cache, credentials và file model tải
   cục bộ không được đưa vào commit bằng `git add -f`.

Thư mục local `OneVoice_Submission_2026_11_02/` là bộ nộp riêng và được root
`.gitignore` loại khỏi repository này. **Lần publish repo nhóm không chứa source
submission**, venv, wheelhouse hay model bundle của nó. Repository này dùng để
phát triển; phần chuẩn bị bài nộp được quản lý độc lập.

## Phạm vi và giấy phép bên thứ ba

Chưa xác minh microphone full-duplex trong môi trường thực, hội thoại hai người
liên tục 30 phút, ngắt mạng vật lý hay toàn ứng dụng E2E trên Snapdragon. Chưa có
voice cloning. Xem [đánh giá kỹ thuật](DuoVoice/PIPELINE_ASSESSMENT.md).

Model và thư viện có giấy phép riêng; xem model card và metadata của package tải
về. Tên module `tts/cosyvoice.py` giữ để tương thích import, backend hiện hành là
Piper/SAPI và Edge tùy chọn; không dùng nó để kết luận đang chạy CosyVoice.
