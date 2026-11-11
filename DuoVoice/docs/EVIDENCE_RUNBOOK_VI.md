# Hướng dẫn lấy 5 log cho build hiện tại

Tài liệu dành cho model/agent hoặc người vận hành tiếp theo. Người sửa source **chưa chạy benchmark, chưa đo model thật và chưa thử mic/loa**. Các lệnh bên dưới là việc cần thực hiện. Không dùng số liệu từ build trước hoặc tự điền kết quả khi chưa quan sát.

## 1. Đầu ra và phạm vi

Sau khi chạy đủ các bước, thư mục suite có đúng 5 file bằng chứng chính:

| File | Tiêu chí | Nguồn đối chiếu |
|---|---|---|
| `01_translation_quality.json` | Accuracy, clarity, naturalness, input/output và lỗi | `quality_review.csv`, manifest, text/WAV/event của session 01 |
| `02_inference_response_time.json` | Component và response time; ms, n, mean/median/P95, warm-up | `session_*/utterance_timings.jsonl`, `events.jsonl`, metadata |
| `03_model_size.json` | Bytes/MB/GB của weights, tài nguyên model và installation riêng | `sizes/file_sizes.jsonl`, SHA-256 và mtime UTC |
| `04_peak_memory.json` | Peak RAM RSS lấy mẫu, VRAM nếu đo được, điều kiện và exit code | `measurements/session_*/measurement.json`, stdout/stderr, NVIDIA raw probe |
| `05_device_operation_ux.json` | Hoàn thành/thất bại, thời lượng thực, điều khiển, gián đoạn và phục hồi | `ux/ux_events.jsonl`, log xuất từ GUI nếu có |

5 file là bản tổng hợp theo quy ước của đội, tương ứng 5 hàng Table 3; BTC không quy định đúng tên 5 JSON. **Giữ toàn bộ thư mục suite** để kiểm chứng raw evidence và `checksums.sha256`. JSON là log máy đọc được; report Markdown/CSV đi kèm giúp đọc thủ công. Timestamp log dùng làm evidence locator, nhưng không thay thế video demo bắt buộc theo Brief Phase 3 mục 7: video thực tế không cắt dựng, thấy thao tác ngắt mạng ngay trước demo, bao phủ kịch bản khoảng 30 phút. `video_sync` chỉ ghi mốc đồng bộ quan sát được.

Với AIBOX 8550 Linux tại campus, dùng [quy trình menu USB và bộ evidence](../campus_8550/PHASE3_READY_VI.md). Các lệnh Windows phía dưới phục vụ runtime PC hoặc tham khảo cơ chế báo cáo.

## 2. Chuẩn bị môi trường

Mở PowerShell tại thư mục source `DuoVoice`, không dùng bản submission riêng. Nếu đang ở repo root:

```powershell
Set-Location D:\IBINU\Contest\OneVoice\DuoVoice
$py = (Resolve-Path .\myenv\Scripts\python.exe).Path
& $py --version
& $py -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Sửa dependency trước khi đo' }
```

Nếu chưa có `myenv`, làm theo [README cài đặt](../README.md) trước. Cần Windows x64/Python 3.12, Tcl/Tk, mic/loa hoạt động. Không tự thay phiên bản dependency giữa các phiên đo.

Chạy kiểm tra logic, không nạp model thật:

```powershell
& $py test_system.py
if ($LASTEXITCODE -ne 0) { throw 'Sửa test trước khi benchmark' }
```

Nếu test GUI bị skip vì `init.tcl`/Tk desktop, sửa cài đặt Python có Tcl/Tk trước bước UX. Test suite xanh với GUI bị skip chưa xác nhận GUI dùng được. Lệnh `& $py -m tkinter` mở cửa sổ kiểm tra; đóng nó trước khi đo.

Chuẩn bị đủ model tại các path trong [models/README.md](../models/README.md): CT2 PhoWhisper, Whisper-small, NLLB và **cả hai** voice Piper ONNX + sidecar. Chuẩn hóa vào `models/...` kể cả khi máy đang có bản khác ở Hugging Face cache để inventory ghi đủ model. `prepare` kiểm tra thư mục có weights; nạp thật trong `run` mới xác nhận được file hợp lệ/đủ tokenizer. Không tải model trong lúc đo.

Dataset gốc giữ nguyên trong `data/`; cần audio và XLSX tham chiếu cho cả Việt→Trung và Trung→Việt. Runner dùng `BTCDatasetLoader`, không sửa reference. Thiếu audio hoặc reference sẽ báo lỗi thay vì âm thầm bỏ mẫu. Nếu nghe thấy audio/reference lệch, ghi vào nhận xét đánh giá; không thay prediction bằng reference.

Đóng GUI/CLI DuoVoice và ứng dụng chiếm CPU/RAM trước khi chạy replay. Cắm điện, chọn power mode ổn định, ghi điều kiện phòng/loa/mic ở bước UX. Không sửa source, dataset, model hoặc thiết bị loa giữa các session trong cùng suite.

```powershell
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:HF_DATASETS_OFFLINE = '1'
$env:DUOVOICE_ALLOW_ONLINE_TTS = '0'
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$suite = Join-Path (Get-Location) ".system_generated\evidence_$stamp"
```

Mỗi lần đo dùng `$suite` mới. Tên thư mục dùng giờ máy; mọi event ghi cả UTC và giờ Việt Nam `+07:00`. Không dùng lại thư mục có session cũ. Output nằm trong vùng Git ignore.

## 3. Tạo manifest và inventory kích thước

```powershell
& $py benchmarks\evidence_suite.py prepare --suite-dir $suite --installation (Get-Location).Path
if ($LASTEXITCODE -ne 0) { throw 'Prepare lỗi: kiểm tra audio/reference/model; sửa xong tạo suite mới' }
Get-Content "$suite\sizes\model_sizes_report.md"
```

Lệnh này không inference. Nó đóng băng danh sách input, reference, đường dẫn audio và hash; quét weights/tokenizer/config, SHA-256 và mtime, tính kích thước installation riêng. Hash model lớn có thể mất thời gian.

`--installation` là thư mục bạn muốn báo tổng cài đặt. Mặc định lệnh trên đo `DuoVoice`, gồm venv, model, dataset và các file local dưới đó; loại `.git` và **suite đang ghi**. Ghi rõ scope này khi nộp, không gọi nó là dung lượng bộ cài tối thiểu. Nếu đo thư mục khác, chỉ định rõ path và giải thích thư mục đó gồm gì. Đóng các tiến trình đang ghi vào installation khi quét.

`weight_bytes` là file weights; `resource_bytes` gồm weights cùng config/tokenizer; tổng tài nguyên loại trùng path giữa nhóm. Bytes là logical file size, không phải allocated disk space. MB = bytes/1.000.000; GB = bytes/1.000.000.000; MiB/GiB dùng 1024. Model lưu FP32 trên đĩa có thể được quantize khi nạp; số này không phải RAM runtime.

## 4. Chạy replay để đo timing, RAM và lưu output dịch

Trước hết tìm ID loa thật (không nạp model):

```powershell
& $py -c "import sounddevice as sd; print(sd.query_devices())"
```

Thử ngắn tùy chọn để kiểm tra setup: tạo **suite khác**, chạy `prepare` vào đó rồi chạy `run --runs 1 --limit 2`. Không gộp thử ngắn vào kết quả đầy đủ. Không dùng `--smoke` trực tiếp của runner cũ vì có sample ID chuyên biệt.

Lượt đầy đủ: ba tiến trình/session độc lập, mỗi session chạy toàn bộ tập hai chiều; 4 warm-up input/session được gắn nhãn và loại khỏi steady-state. Thứ tự input được shuffle bằng seed cố định theo phiên, xen kẽ hai chiều. Lệnh mặc định có phát loa:

```powershell
& $py benchmarks\evidence_suite.py run --suite-dir $suite --runs 3
if ($LASTEXITCODE -ne 0) { Write-Warning 'Có lỗi: giữ nguyên log, không coi suite là PASS' }
```

Có thể thêm `--speaker-device ID_THAT` với ID số từ danh sách. **Không chép nguyên chữ ID_THAT vào lệnh.** Nếu muốn đo mode thủ công, thêm `--mode manual` và dùng suite riêng; mặc định là `auto`, có cả nhận ngôn ngữ. Để đo trên một tập nhỏ có chủ đích, thêm `--limit N`, ghi rõ N mỗi chiều. Không trình bày tập nhỏ như full corpus.

Nếu không có thiết bị playback, thêm `--no-playback` và ghi nhận giới hạn; `speech_end_to_playback_ms` phải null. Phép này không chứng minh loa hoạt động. UX vẫn cần thực hiện hoặc ghi aborted/incomplete.

Nếu máy chạy CUDA/NVIDIA, thêm `--sample-nvidia-vram` vào lệnh `run`. Cần `nvidia-smi` trong PATH. Probe chạy riêng mỗi 1 s và lưu raw stdout/stderr, PID, bytes; RSS vẫn lấy mẫu 100 ms. Có overhead probe nên ghi tùy chọn này khi so sánh. Windows WDDM có thể trả N/A: log giữ null/unavailable, không gán 0. Máy CPU-only xác nhận từ `session_*/run_metadata.json → inference_config → asr_vi.device / asr_zh.device / nmt.device`; khi đó ghi “VRAM không áp dụng, backend CPU”. Không kết luận CPU-only chỉ từ việc `nvidia-smi` không tồn tại. Bộ đo chưa hỗ trợ VRAM AMD/iGPU; nếu backend dùng chúng, phải đo bổ sung bằng công cụ phù hợp rồi nêu rõ công cụ/điều kiện.

Mỗi phiên có `events.jsonl`, `input_results.jsonl`, `utterance_timings.jsonl`, `output_audio/` và `run_metadata.json`; wrapper có stdout/stderr và `measurement.json`. TTS cache bị tắt; output giữ backend thực, không dùng reference làm bản dịch. Startup/ready được ghi riêng. Source, model và manifest có hash trước/sau. Socket guard chỉ chặn các Python socket API trong process con, không chứng minh máy đã ngắt mạng vật lý.

Timing dùng `perf_counter_ns`/monotonic:

- ASR: `asr_start → asr_end`; nhận ngôn ngữ có metric riêng.
- NMT: `translation_start → translation_end`.
- TTS compute: tổng compute từng chunk; `tts_wall_ms` có thể gồm chờ playback.
- Response waveform: frame speech cuối do VAD xác định → waveform đầy đủ; gồm endpoint wait và queue.
- Response playback: frame speech cuối do VAD xác định → driver-estimated onset chunk đầu; không phải thời điểm âm thanh tới tai.
- Thống kê: n segment hợp lệ, missing/failed riêng, mean/median/P95 nearest-rank; không cộng trung bình ASR/NMT/TTS thành E2E. Đơn vị ms.

RAM là tổng RSS process + descendants, gồm nạp model/warm-up/replay/playback; có thể đếm trùng shared pages và bỏ lỡ peak ngắn giữa hai mẫu. Báo số mẫu, chu kỳ, OS/CPU/RAM, command và exit code kèm kết quả. Không gọi sampled RSS là absolute peak hoặc VRAM.

Nếu lệnh dừng vì lỗi, xem `run_status.json`, session metadata và stderr. Runner dừng khi một session lỗi để không chạy tiếp vô ích. Không xóa input lỗi, không nối thêm phiên khác build vào cùng suite. Sau khi sửa setup/source, tạo suite mới từ bước 2; có thể vẫn xuất suite lỗi để ghi nhận failure nếu có execution manifest và dữ liệu UX. Nếu thiếu log từ setup, giữ lỗi đó, không tạo dữ liệu mẫu thay thế.

## 5. Lấy bằng chứng chất lượng và chấm

```powershell
& $py benchmarks\evidence_suite.py quality --suite-dir $suite
if ($LASTEXITCODE -ne 0) { throw 'Không tạo được bảng chất lượng' }
```

Tạo `quality_review.csv` và `01_translation_quality.json`. Chỉ dùng session 01 để không đếm lặp cùng input qua ba phiên. Mỗi hàng là một input steady-state, ghép segment theo thứ tự, giữ input lỗi/không output. `n_inputs`, `n_failed_inputs` và coverage phải được báo cùng điểm. Khi chưa chấm, `scores` là null.

Người song ngữ hoặc model đánh giá mở CSV UTF-8, đối chiếu `source_reference`, `actual_asr`, `actual_translation`, `target_reference`; nghe WAV nguồn/đích nếu có khả năng. Source reference là căn cứ ngữ nghĩa nhưng có thể lệch audio; ghi lệch vào notes. Tách lỗi ASR và lỗi dịch. Không đánh đồng khác cách diễn đạt với sai ý. Thang điểm nội bộ **1–5** cho từng chiều:

| Điểm | Accuracy | Clarity | Naturalness |
|---|---|---|---|
| 1 | Không output hoặc sai phần lớn ý | Không hiểu được | Không thành câu/ngôn ngữ đích |
| 2 | Sai ý chính hoặc thiếu nhiều | Khó hiểu | Nhiều cấu trúc không tự nhiên |
| 3 | Đúng ý chính, còn lỗi đáng kể | Hiểu được, còn mơ hồ | Dùng được nhưng gượng |
| 4 | Đúng phần lớn, lỗi nhỏ | Rõ, lỗi nhỏ | Khá tự nhiên |
| 5 | Giữ đủ ý, số, đơn vị, phủ định | Rõ ràng đầy đủ | Tự nhiên trong ngữ cảnh |

Chỉ sửa các cột `reviewer`, `method`, `accuracy`, `clarity`, `naturalness`, `notes`. Điểm phải là số nguyên 1..5. Ghi reviewer có danh tính; method là `human bilingual` hoặc tên model/version, prompt/rubric và phương pháp chấm thực sự. `notes` ghi lý do, lỗi số/phủ định/thuật ngữ/ASR/thiếu output, bất đồng audio-reference và giới hạn nếu chỉ chấm văn bản. Không gắn nhãn “human” cho model hoặc “LLM judge” cho heuristic so khớp ký tự. Không sửa các cột evidence hay bỏ hàng lỗi. Agent không có khả năng chấm thì để trống và báo pending.

Chạy lại để cập nhật score từ CSV; không ghi đè CSV đã có:

```powershell
& $py benchmarks\evidence_suite.py quality --suite-dir $suite
if ($LASTEXITCODE -ne 0) { throw 'Review không hợp lệ: kiểm tra ID, điểm, reviewer/method/notes hoặc evidence đã bị sửa' }
```

Mean tính trên **n_reviewed**, không phải toàn test set nếu chưa chấm hết; coverage và thất bại luôn đi cùng. Đây là rubric judgment, không phải “% translation accuracy”, BLEU hay COMET. Khi nộp, chọn ví dụ có ID/file/timestamp từ JSON: ít nhất hai ca mỗi chiều, gồm cả ca tốt và lỗi nếu có; mô tả cách chọn, không chỉ lấy câu đẹp. JSON giữ toàn bộ ví dụ/lỗi để người đọc tự đối chiếu event_seq trong raw events. Không suy ra naturalness giọng đọc từ điểm tự nhiên của văn bản.

## 6. Thực hiện kịch bản vận hành trên thiết bị thật

Replay không thay thế bước này. Dùng một terminal riêng để ghi **sự kiện ngay lúc quan sát**, một terminal khác mở GUI. Cần người/agent có khả năng điều khiển và kiểm tra mic/loa thật. Nếu không thể quan sát, ghi aborted/incomplete; không tuyên bố completed từ log replay.

Terminal A (tại `DuoVoice`, gán `$py` và **chép đúng `$suite` đã có**, không tạo timestamp mới):

```powershell
$py = (Resolve-Path .\myenv\Scripts\python.exe).Path
$suite = 'DUONG_DAN_SUITE_DA_TAO'
$build = (& git rev-parse HEAD).Trim()
& $py benchmarks\record_device_ux.py --output-dir "$suite\ux" --scenario 'Hoi thoai Viet-Trung, mic va loa that, hai chieu va dieu khien' --build $build
```

`$build` là commit tham khảo; build có thể dirty. Trước khi mở app, lưu snapshot của source và thiết bị vào suite (Terminal B dùng cùng `$suite`):

```powershell
& $py -c "import json; from pathlib import Path; from benchmarks.run_response_time_benchmark import source_snapshot, _git_info; Path(r'$suite\ux_build.json').write_text(json.dumps({'source': source_snapshot(), 'git': _git_info()}, indent=2), encoding='utf-8')"
& $py -c "import sounddevice as sd; print(sd.query_devices())" | Out-File -Encoding utf8 "$suite\audio_devices.txt"
.\run_offline.bat
```

Trình tự thử; Terminal A nhập từng dòng khi sự kiện xảy ra, phần NOTE thay bằng quan sát thực:

1. Nhập `scenario_start` trước lúc mở GUI để duration gồm startup. Nhập `note` kèm OS/CPU/RAM, nguồn điện, mic/loa ID, môi trường ồn, khoảng cách mic và mode auto. Ghi `note model-ready` đúng lúc thấy sẵn sàng.
2. Chọn mic/loa, Test Loa; chỉ ghi `control test-speaker output-heard` nếu nghe được. Bấm BẮT ĐẦU HỘI THOẠI và ghi `control start-conversation`.
3. Nói ít nhất 3 câu tiếng Việt và 3 câu tiếng Trung, luân phiên. Có một câu số/đơn vị, một câu phủ định, một câu dài hơn. Ghi nguyên câu nguồn và output quan sát trong `note`. Ví dụ nội dung có thể thử: “Không bật máy, chờ kiểm tra áp suất”; “请把温度设为三十度。” Không coi câu ví dụ là kết quả đã có.
4. Khi đang đọc, bấm NGẮT PHÁT; ghi `control interrupt-playback` rồi `note` mô tả âm thanh có dừng không và app có tiếp tục nhận câu sau không. Đổi manual/auto nếu thực sự thử; ghi mỗi lần thao tác.
5. DỪNG rồi BẮT ĐẦU hội thoại, thử câu mới và kiểm tra GUI còn phản hồi. Chỉ ghi `recovery` sau khi quan sát phục hồi. Nếu không có gián đoạn, ghi rõ không quan sát thấy thay vì dựng lỗi.
6. Nếu có lỗi/mất mic/timeout: `interruption NOI_DUNG`; ghi cách xử lý và kết quả thật bằng `recovery NOI_DUNG`. Không che lỗi khỏi scenario.
7. Dùng Xuất log của GUI để lưu vào `$suite\gui_session.json` nếu có record; đây là bằng chứng hỗ trợ, không phải UX tự động. Ghi `note gui-log-saved` sau khi thấy file.
8. Đóng GUI, nhập `scenario_end completed NOI_DUNG_DA_XAC_NHAN` chỉ khi các bước cần thử đã hoàn tất. Nếu bỏ dở dùng `scenario_end aborted LY_DO`. EOF/Ctrl+C khi chưa có end giữ incomplete, duration null. Log ghi thời gian từ marker start đến end theo monotonic, không dùng thời lượng dự kiến làm thực tế.

Ví dụ **cú pháp**, không paste thành một kịch bản kết quả giả:

```text
scenario_start
note OS, mic ID, speaker ID, mode, room conditions observed now
control start-conversation
note exact observed input and output
interruption actual problem only if observed
recovery actual action and observed result
scenario_end completed actual completion evidence
```

Không yêu cầu video 30 phút hoặc lời dẫn cũ. Muốn thử độ bền 30 phút thì chạy thật, dùng `--expected-duration-s 1800` chỉ làm mục tiêu; duration thực vẫn lấy từ start/end. Việc ghi timestamp bằng tay có độ trễ thao tác, không phải phép đo reaction time tự động.

## 7. Xuất 5 log, kiểm tra và bàn giao

```powershell
& $py benchmarks\evidence_suite.py export --suite-dir $suite
if ($LASTEXITCODE -ne 0) { throw 'Export lỗi: kiểm tra run_plan/run_status, session, sizes và ux; không tự tạo log thay thế' }
Get-ChildItem $suite -Filter '0*.json' | Select-Object Name, Length
Get-Content "$suite\inference_response_time_report.md"
Get-Content "$suite\ux\device_operation_ux_report.md"
```

Export tính lại chất lượng/timing/memory từ raw, UX từ event, sao chép inventory size và ghi checksum toàn bộ suite. Có thể chạy lại sau khi chấm thêm CSV; không sửa raw bằng tay. Không mở app đang ghi log trong lúc export/hash.

Kiểm tra trước khi giao:

- 5 file chính có parse được; `n_reviewed`/`n_unreviewed` đúng phạm vi, có reviewer/method và ví dụ/lỗi thực.
- Đọc `02... → suite_plan`, `run_status`, từng `session_metadata`: số phiên yêu cầu/thực chạy, exit code, source/model/manifest có đổi hay không; không trích mean/P95 của các build khác nhau như một kết quả chung.
- `groups → pooled_steady_state → metrics` là thống kê sau warm-up. `n_valid`, `n_missing`, `n_failed` dùng đơn vị segment; input coverage dùng input attempt.
- `03...` có đủ model weights; kiểm tra installation root/scope. `04...` có số mẫu RSS và RAM > 0 hoặc lý do unavailable; VRAM thiếu phải nêu rõ.
- `05...` có observation timestamp, completed/aborted/incomplete, duration thực, control/interruption/recovery; không suy diễn hoàn thành từ thời gian dự kiến.
- Chạy kiểm tra checksum sau cùng nếu đã sao chép suite:

```powershell
& $py -c "from pathlib import Path; from benchmarks.record_model_sizes import digest; root=Path(r'$suite'); rows=[line.split('  ',1) for line in (root/'checksums.sha256').read_text(encoding='utf-8').splitlines()]; bad=[name for expected,name in rows if not (root/name).is_file() or digest(root/name)!=expected]; print('Mismatches:',bad); raise SystemExit(bool(bad))"
```

Gửi cả suite hoặc nén nó, kèm 5 JSON chính. Đây là bằng chứng của máy thực chạy và build/hash được ghi; không suy rộng thành kết quả điện thoại Snapdragon, full-duplex âm học hoặc test ẩn của ban tổ chức.
