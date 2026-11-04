# DuoVoice — hướng dẫn ứng dụng và phát triển

DuoVoice thực hiện speech-to-speech Việt ↔ Trung trên PC. Tài liệu này mô tả
source đang chạy; [README gốc](../README.md) tổng hợp hệ thống và số liệu.

Cập nhật local 04/11: [tối ưu TTS/capture và số đo trước–sau](docs/OPTIMIZATION_2026_11_04.md).
Lượt tiếp theo: [nhận dạng qua mic, giới hạn câu dài và phát từng cụm](docs/LONG_SPEECH_2026_11_04.md).
Đợt rà soát theo đề thi: [đối chiếu Brief/template, kế hoạch và tối ưu đã làm](docs/PHASE3_REVIEW_AND_PLAN_2026_11_04.md).
Source này là bản dùng để đồng bộ code vào gói submission ngày 04/11; gói nộp
giữ bộ cài/model/wheelhouse riêng, không nằm trong repo nhóm. Runtime không cần
dependency mới so với bộ đã kiểm thử. Thư mục gói nộp giữ tên ngày 02/11;
phiên bản và ngày đồng bộ thực tế được ghi tại `docs/BUILD_INFO.json` trong gói.

## 1. Môi trường

Môi trường đã thử: Windows 11 x64, CPython 3.12.8, Intel Core Ultra 7 155H, RAM 16 GB.
GUI dùng Tkinter; audio I/O dùng sounddevice/PortAudio. CPU là cấu hình tham chiếu;
code có nhánh CUDA khi khả dụng nhưng số liệu benchmark hiện hành là CPU.
Các launcher `.bat` dùng CRLF và trả lại exit code của Python.

Từ thư mục repo đã clone, chạy `cd DuoVoice` trước các lệnh bên dưới:

```powershell
python -m venv myenv
.\myenv\Scripts\python.exe -m pip install torch==2.11.0+cpu torchaudio==2.11.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\myenv\Scripts\python.exe -m pip install -r requirements.txt
.\myenv\Scripts\python.exe -m pip check
```

`requirements.txt` ghim dependency runtime. Dùng Python trong `myenv` để tránh
nhầm interpreter. Qualcomm SDK không bắt buộc cho GUI/CLI/test phần mềm:

```powershell
.\myenv\Scripts\python.exe -m pip install -r requirements-qualcomm.txt
```

Không cần `qai-hub-models` cho pipeline PC này. Nếu thử model zoo khác với bộ
dependency hiện hành, dùng môi trường riêng để tránh thay môi trường đã kiểm tra.

## 2. Chuẩn bị model

[Hướng dẫn model](models/README.md) có lệnh tải/conversion và cấu trúc thư mục.

| Công đoạn | Chiều/ngôn ngữ | Model/backend |
| --- | --- | --- |
| ASR | Việt | `vinai/PhoWhisper-small`, ưu tiên CTranslate2 INT8 |
| ASR | Trung | `openai/whisper-small`, PyTorch; dynamic INT8 Linear trên CPU khi áp dụng được |
| NMT | Việt ↔ Trung | `facebook/nllb-200-distilled-600M`, PyTorch |
| TTS | Việt | Piper `vi_VN-vais1000-medium` qua ONNX Runtime CPU |
| TTS | Trung | Piper `zh_CN-huayan-medium` qua ONNX Runtime CPU |

Whisper/NLLB ưu tiên `models/hf/...` khi có, nếu không dùng cache Hugging Face
đã chuẩn bị. PhoWhisper CT2 ở `models/ct2/phowhisper-small-int8`. Piper ở `models/tts`.
Runtime load với `local_files_only=True`; thiếu tài nguyên phải chuẩn bị model,
không đợi ứng dụng tự tải. Ready chỉ xuất hiện khi ASR/NMT và cả hai voice TTS
đã warm-up thành công. TTS warm-up không phát loa và không ghi cache; lần mở app
có thể lâu hơn nhưng câu dịch đầu tiên không phải nạp voice tại chỗ.

## 3. Chạy offline và lựa chọn TTS

Tải dependency/model lúc có mạng; sau đó có thể yêu cầu chế độ offline rõ ràng:

```powershell
.\run_offline.bat
```

Launcher này ép tắt online TTS kể cả khi môi trường trước đó bật nó. Có thể cấu
hình thủ công cho CLI hoặc launcher phát triển:

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:DUOVOICE_ALLOW_ONLINE_TTS = '0'
.\run_gui.bat
```

Piper là backend local chính. SAPI là fallback khi máy có voice đúng ngôn ngữ.
Edge TTS chỉ được phép khi đặt `DUOVOICE_ALLOW_ONLINE_TTS=1` trước khi chạy; trường
backend của kết quả cho biết đã dùng gì. Cache speech hiện hành ở `cache/speech_v2`
và chỉ nhận file có metadata backend hợp lệ. Toàn bộ cache không nằm trong Git.
Runner replay tự tắt TTS cache để đo việc sinh speech mới.
GUI xuất cả `tts_backend`, `tts_cache_enabled` và backend từng cụm để phân biệt
cache hit với inference; cùng một response có thể chứa cả hai loại cụm.

Để tạo cache cho một câu cụ thể, dùng script tùy chọn `prewarm_tts_cache.py`:

```powershell
.\myenv\Scripts\python.exe prewarm_tts_cache.py --text "Dừng máy ngay." --lang vi
```

Script chỉ chạy TTS cho văn bản được truyền vào; không chạy ASR/NMT hay nạp toàn
bộ dataset. Cache câu cố định này khác với bước nạp model TTS trước Ready.

## 4. Sử dụng GUI

```powershell
.\run_gui.bat
```

1. Chờ nạp hai ASR và NLLB đến Ready; lần khởi tạo đầu có thể lâu hơn các câu sau.
2. Chọn **Mic** và **Loa**; dùng **Test Loa** để kiểm tra output. Chuông thử loa
   chỉ kiểm tra thiết bị, không phải kết quả TTS.
3. Chọn chiều dịch, nhấn **START LIVE TRANSLATION**, nói rõ và có khoảng ngắt câu.
4. Dùng **ĐẢO CHIỀU** để đổi Việt–Trung; **NGẮT PHÁT** hủy speech đang/chờ phát.
5. Quick Test có các kiểu đầu vào khác nhau:
   - **Test Audio (.wav):** dùng audio nguồn thật để chạy ASR → NMT → TTS.
   - **Run Test Sentence** hoặc tự nhập câu: bắt đầu từ văn bản, bỏ qua ASR.
   - **Phát Lại Âm Thanh:** nghe lại output đã có, không phải lần suy luận mới.
6. Có thể copy bản dịch hoặc xuất log benchmark từ GUI. Ghi rõ chế độ đầu vào và
   backend khi trích số liệu; không so text/cache replay với audio E2E như cùng phép đo.

ASR live mặc định xử lý theo endpoint, interim decoding tắt. TTS chia cụm sau khi
NMT đã dịch xong. Không dùng tên class/API “streaming” làm bằng chứng dịch từng token.

## 5. Sử dụng CLI

```powershell
.\run_cli.bat --help
.\run_cli.bat --list-devices
.\run_cli.bat --mic-device 21
```

CLI mặc định dùng chiều ngôn ngữ trong `config.py` (`cfg.src_lang`, `cfg.tgt_lang`).
Dùng GUI để đổi chiều tương tác. Các tùy chọn CLI thực tế:

| Tham số | Công dụng |
| --- | --- |
| `--list-devices` | Liệt kê audio devices và thoát |
| `--mic-device ID` | Chọn input device; bỏ trống dùng mặc định hệ thống |
| `--dual-mic` | Bật beamforming cho fixture microphone độc lập đã hiệu chuẩn |
| `--aec-delay-ms N` | Độ trễ reference loa–mic do nhóm đo trên fixture |
| `--barge-in` | Bật thử nghiệm hủy response/playback khi xác nhận speech onset |

Ví dụ cho fixture **đã hiệu chuẩn**:

```powershell
.\run_cli.bat --mic-device 21 --dual-mic --aec-delay-ms 40 --barge-in
```

`21` và `40` là giá trị minh họa, không phải calibration đã đo cho máy của bạn.
Beamforming/barge-in tắt mặc định. Stereo input của laptop không tự động tương đương
hai microphone MEMS được đồng bộ và hiệu chuẩn. Ctrl+C dừng CLI.

## 6. Luồng xử lý và cấu hình

| Phần source | Trách nhiệm |
| --- | --- |
| `app.py`, `ui/app_gui.py` | CLI/GUI, chọn device, callback hiển thị và điều khiển |
| `pipeline.py` | Capture/inference workers, hàng đợi, warm-up, generation/cancellation |
| `audio/` | Resampling, tiền xử lý, endpoint/VAD, AEC reference, playback |
| `asr/whisper.py`, `asr/phowhisper.py` | Model ASR và gom utterance |
| `nmt/nllb.py` | Dịch thật bằng NLLB, FLORES language codes |
| `tts/cosyvoice.py` | Piper/SAPI, Edge tùy chọn, cache speech có metadata |
| `dataset_loader.py` | Đọc XLSX/text/audio gốc bằng standard library, không sửa dataset |
| `runtime/` | Export/kiểm tra ONNX, chuẩn bị data và AI Hub workflow |

`config.py` chứa đường dẫn và các ngưỡng. Capture chuẩn nội bộ **16 kHz**, frame
**30 ms**; backlog frame giới hạn **100 frame**. Endpoint silence mặc định
**450 ms**, utterance buffer tối đa **30 s**, interim ASR mặc định tắt.
Piper output được resample về **24 kHz**; playback resample theo output device.
Native writer ghi từng block tối đa khoảng **100 ms** để hỗ trợ ngắt phát.
Live buffer cấp sẵn khoảng 1,92 MB, chốt đúng cửa sổ 30 s và giữ frame dư cho đoạn
tiếp theo. WAV trực tiếp dài hơn 30 s đi qua các cửa sổ Transformers liên tiếp;
chưa có overlap, nên từ tại biên vẫn cần kiểm tra chất lượng riêng.

Tiền xử lý mic giữ trạng thái high-pass giữa các frame, không trừ trung bình riêng
từng frame 30 ms. ASR mặc định giữ beam 1, domain prompt tắt. Nhánh Transformers
cho phép tối đa 444 token mới, giảm theo độ dài prompt nếu bật; vẫn có giới hạn
decoder và cửa sổ audio. NLLB nhận tối đa 1024 token đầu vào và sinh tối đa 512
token mới; báo lỗi khi vượt giới hạn thay vì trả bản dịch bị cắt như đã hoàn tất.

Sau khi có toàn bộ bản dịch, live mic và phần thử trong GUI chia lời đọc theo dấu
câu/mệnh đề, với giới hạn mềm 160 ký tự Việt hoặc 80 ký tự Trung. Số thập phân,
giờ và chuỗi số không bị cắt giữa chừng. Cụm đầu được đưa tới playback ngay,
không đợi sinh hết câu; thao tác ngắt hủy các cụm còn lại. WAV xuất vẫn chứa toàn
bộ lời đọc một lần. Đây là phát TTS theo cụm, chưa phải ASR/NMT theo từng token.

Trong record mới, `tts_ms` là tổng thời gian sinh các cụm; `tts_first_chunk_ms`
là lúc cụm đầu sẵn sàng; `tts_wall_ms` gồm cả thời gian chờ hàng đợi phát. Vì vậy
`speech_end_to_waveform_ms` có thể gồm chờ phát với câu nhiều cụm và không còn
so sánh trực tiếp với chế độ sinh toàn bộ waveform trước phát của benchmark cũ.
`speech_end_to_playback_ms` mới là mốc bắt đầu phát do driver ước lượng; đây vẫn
không phải thời điểm âm thanh tới tai. Chia cụm có thể thêm khoảng nghỉ và tăng
tổng chi phí sinh; mục tiêu là giảm chờ tới cụm đầu.

Capture tiếp tục khi inference/playback chạy. Câu hoàn chỉnh mang cặp ngôn ngữ và
cancellation generation vào hàng đợi; audio discontinuity/overload được ghi nhận.
PCM đã lên lịch phát cấp reference cho AEC qua timestamp ước lượng của driver.
AEC NLMS hiện là baseline tham chiếu, chưa có nghiệm thu âm học full-duplex.

## 7. Kiểm thử và benchmark

```powershell
# Regression suite; lượt rà soát Phase 3 local 04/11: 137 test, OK, 1 skip
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe -m pip check
# Speech thật của cả hai voice, ghi WAV vào .system_generated/tts_checks
.\myenv\Scripts\python.exe test_new_tts.py
# Replay model thật hai chiều, bật loa
.\myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 2 --playback --output .system_generated\smoke\replay.json
# Phân tích lexical và latency từ đúng file replay vừa ghi
.\myenv\Scripts\python.exe benchmarks\analyze_replay.py --input .system_generated\smoke\replay.json --output .system_generated\smoke\analysis.json
```

Dùng output mới cho mỗi lần đo. Phân tích từ chối ghi đè output đã tồn tại.
Muốn chạy toàn bộ bộ Việt–Trung bằng replay, đặt `--pair both --limit 180` và
chọn output mới; thời gian chạy phụ thuộc máy. `--fast` bỏ nhịp thời gian thực,
không dùng latency đó làm trải nghiệm sau khi người dùng dứt lời.

[Benchmark README](benchmarks/README.md) có số liệu, raw evidence, định nghĩa và
lệnh đo RSS/network. Bộ test không tải model hay submit cloud job; biên I/O được
cô lập, có check real Piper tùy tài nguyên. Unit test không thay thế replay thật.

## 8. Qualcomm AI Hub và QDC

PC runtime không gọi Qualcomm cloud. Workflow phát triển tùy chọn:

1. Export graph từ model đã huấn luyện; kiểm tra artifact, external weights và hash.
2. `runtime/prepare_aihub_data.py` tạo calibration/evaluation tách ID và CPU reference.
3. `runtime/aihub_workflow.py` thực hiện prepare/PTQ/compile/inference/profile,
   tải output, đối chiếu sai số và lưu manifest. Job lỗi không biến thành timing giả.

Ví dụ ASR encoder W8A16 (`--precision int16`):

```powershell
.\myenv\Scripts\python.exe runtime\export_real_models.py --export-asr-encoder --output-dir .system_generated\export
.\myenv\Scripts\python.exe runtime\prepare_aihub_data.py --component asr_encoder --model .system_generated\export\phowhisper_small_encoder_fp32.onnx --output .system_generated\asr_data --calibration-count 32 --evaluation-count 10
.\myenv\Scripts\python.exe run_qualcomm_workflow.py --model .system_generated\export\phowhisper_small_encoder_fp32.onnx --data .system_generated\asr_data --run-dir .system_generated\aihub_new_run --component asr_encoder --precision int16 --target qnn_dlc
```

Lệnh cuối submit job thực và cần tài khoản/SDK/credentials đã cấu hình. Đặt token
qua biến `QUALCOMM_AI_HUB_API_TOKEN` hoặc cấu hình SDK ngoài repository; không lưu
token trong source, command history có giá trị literal hay commit. `--resume`
dùng để tiếp tục cùng cấu hình; artifact/hash khác sẽ bị từ chối.

NMT encoder body dùng `runtime/export_nmt_body.py`; Piper vocoder segment dùng
`runtime/export_piper_vocoder.py`; xem `--help` và manifest của phép đo cần tái lập.
`run_qdc_benchmark.py`, `run_multidevice_benchmark.py` và một số entry point cũ
chỉ chuyển tới verified workflow; không còn interface toy benchmark trước đây.

QDC/ADB là nhánh kiểm tra thiết bị riêng. Cần Android platform-tools/`adb` trên
PATH hoặc bản local được ignore, session và SSH key cá nhân. Kết nối/copy model
qua ADB không chứng minh graph đã inference. Không chạy script thiết bị khi chỉ
muốn dùng GUI/CLI trên PC.

## 9. Xử lý lỗi

| Hiện tượng | Kiểm tra |
| --- | --- |
| `ModuleNotFoundError` | Dùng `myenv\Scripts\python.exe`, cài requirements và chạy `pip check` |
| Không có Tkinter | Cài CPython Windows có Tcl/Tk; `python -m tkinter` kiểm tra nền tảng |
| Không tới Ready | Đọc lỗi model load; kiểm tra model/tokenizer thật và đường dẫn local/cache |
| Thiếu voice / TTS lỗi | Tải đủ ONNX và `.onnx.json` cho cả hai ngôn ngữ; chạy `test_new_tts.py` |
| Không thu được mic | Quyền microphone Windows, đúng input device, đúng chiều ngôn ngữ, mức âm lượng |
| Không nghe output | Chọn đúng Loa, Test Loa, kiểm tra native output/underflow trong log |
| `overload` hoặc drop tăng | Máy không theo kịp workload; giảm tải, đọc queue/drop counters trước khi trích latency |
| Dịch sai từ/số/phủ định | Lưu input, prediction và reference; kiểm tra song ngữ, không sửa đáp án vào model output |
| Raw tensor chỉ vài trăm byte | Chạy `git lfs pull` để lấy payload thay cho LFS pointer |
| File legacy model không tồn tại | Các stub/tokenizer giả đã được bỏ; tải model thật theo `models/README.md` |

## 10. Bằng chứng và giới hạn

Đợt đầy đủ 31/10: 360 đầu vào, 387 đoạn, waveform mean **3.985,27 ms**, playback
mean **4.605,46 ms**, sampled process-tree peak RSS **5,144 GiB**. WER/CER và
P95 được trình bày đầy đủ tại [benchmark](benchmarks/README.md).

`passed` nghĩa pipeline không ghi nhận lỗi runtime trong scope của phép thử.
Không có nghĩa toàn bộ bản dịch đúng, AEC đã xử lý double-talk hoặc Snapdragon
đã chạy trọn pipeline. Voice cloning chưa được triển khai. Các module compatibility
còn trong source có thể báo rõ “not implemented” khi gọi API chưa có backend thật.

Repo nhóm không chứa wheelhouse/model bundle của bài nộp. Thư mục submission local
được ignore và không được đưa vào lần push repo này. [Mục lục tài liệu](docs/README.md).
