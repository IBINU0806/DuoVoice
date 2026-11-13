# Bộ kiểm thử OneVoice / DuoVoice trên KIMQ8550

Gói này chuẩn bị cho ca kiểm thử AIBOX 8550 tại VNG Campus theo thông báo BTC và tài liệu Drive. Pipeline CPU và phép đo component DSP/NPU là hai kết quả riêng. Chỉ sau khi chạy thực tế trên box mới xác nhận được khả năng tương thích và hiệu năng QCS8550.

**Quy trình mới để lấy evidence Phase 3:** mở `CHAY_CAMPUS.bat` trong gói và làm theo [PHASE3_READY_VI.md](PHASE3_READY_VI.md). Menu lo việc chép/cài/chạy/xuất/thu file; video thực tế và review chất lượng vẫn cần người thực hiện. Hướng dẫn chi tiết phía dưới là thao tác thủ công/dự phòng.

## 1. Căn cứ và phạm vi

- Thông báo BTC do người dùng cung cấp: mang laptop/sạc, model, ứng dụng, dữ liệu, USB-C truyền dữ liệu và cáp/đầu chuyển màn hình; tải trước tài nguyên; tài khoản thiết bị nhận tại chỗ. Mỗi ca 3 giờ; lịch đã do đội đăng ký.
- [Thư mục đúng KIMQ8550](https://drive.google.com/drive/folders/1UueIklWk680PF2GUyjkIDnpn4W_kuX94).
- [HSPTek Carrier Board User Guide](https://drive.google.com/file/d/1WWnapmoXo8myebtkOflyol7DK3WDXAgm/view): Ubuntu 22.04, RAM 16 GB, UFS 128 GB; SSH/ADB; micro-USB console 115200; USB-C → HDMI qua DisplayPort; QAIRT QNN/SNPE; thư viện ARM64 và Hexagon v73; hai lệnh platform validator.
- [Ubuntu source build guide](https://drive.google.com/file/d/1sq7Tap6df8ZOwmuyBgB2rmZrXRxTbe91/view): build OS/kernel cần HSPTek cấp quyền SSH. Không cần bước này để chạy ứng dụng.
- [OS Update Guide](https://drive.google.com/file/d/18Nmq-hGtEySJGCs5ht9394uBPNZT4e0x/view): flash xóa dữ liệu. Bộ công cụ này không flash, reboot, thay mật khẩu, ghi đè thư viện hệ thống hoặc chỉnh mạng.

Việc dùng thư mục riêng, kiểm tra hash và từ chối CPU fallback là lựa chọn triển khai của đội. Tài liệu HSPTek có ví dụ cài thư viện hệ thống; nếu thiếu runtime, nhờ kỹ thuật viên thiết lập theo đúng phiên bản thiết bị. Phiên bản SDK trong ví dụ không được coi là phiên bản chắc chắn đang cài tại campus.

## 2. Chuẩn bị vật dụng

- [ ] Laptop + sạc; đủ dung lượng cho gói và kết quả, ít nhất 15 GB trống là mức dự phòng của đội.
- [ ] Cáp USB-C truyền dữ liệu, một cáp dự phòng nếu có.
- [ ] Ethernet và USB → Ethernet nếu laptop thiếu cổng.
- [ ] Đầu chuyển USB-C → HDMI hỗ trợ DP Alt Mode + dây HDMI.
- [ ] Mic USB và tai nghe để giảm âm loa lọt ngược vào mic.
- [ ] Micro-USB dự phòng cho console; USB/SSD chứa bản sao gói.
- [ ] Model, tokenizer, dữ liệu, PDF hướng dẫn, dependency đã có trong máy.
- [ ] Tài khoản Qualcomm nếu cần tải QAIRT; không đưa token/mật khẩu vào gói.

Tài khoản và mật khẩu box lấy từ BTC tại chỗ. Không mặc định dùng tài khoản mẫu trong PDF.

## 3. Nội dung gói và trạng thái

```text
source/DuoVoice/          source chạy PC/CLI, giữ nguyên cấu trúc model path
source/DuoVoice/models/   PhoWhisper CT2, Whisper-small, NLLB, hai voice Piper
source/DuoVoice/data/     bản sao dữ liệu Việt–Trung; không sửa bản gốc BTC
testdata/dataset.jsonl    manifest tương đối có hash audio và reference hai chiều
deployment/              ASR encoder và Piper vocoder thật + tensors tham chiếu
deployment/snpe/         DLC FP32/INT8 đã convert; xem validation.json từng bản
dependencies/cp310/      wheels ARM64 cho Python 3.10 + lock SHA-256
dependencies/cp312/      wheels ARM64 cho Python 3.12 + lock SHA-256
documents/               PDF và nguồn hướng dẫn tải từ Drive
sdk/                     phần QAIRT Community gốc được chọn cho host/ARM64/v73
results/                 log, profile, WAV, baseline và kết quả campus
manifest.json            hash tài nguyên và source trước khi mang đi
```

Python 3.12 giữ các phiên bản trực tiếp của runtime PC. Python 3.10 dùng NumPy 2.2.6 / SciPy 1.15.3 vì hai pin PC yêu cầu Python >=3.11. Cả hai bộ ARM64 cần `pip check`, import và smoke test trên box; tải wheel thành công chưa chứng minh runtime hoạt động. Không sao chép venv Windows sang Linux.

QNN EP cần bản ONNX Runtime có QNN và đúng `libQnnHtp.so`. Wheel `onnxruntime` thông thường trong gói phục vụ CPU. QAIRT Community 2.52.0.261104 được tải từ nút Get Software chính thức; `sdk_subset.json` ghi các file gốc đã chọn, CRC ZIP và nguồn tải. Có tài liệu offline, host tools Linux/Windows x64, target aarch64-oe-linux-gcc11.2 và Hexagon v73; đây là tập con của SDK, chưa cài hoặc xác minh tương thích với box. Hai component là encoder ASR và một đoạn vocoder Piper, không phải toàn bộ ASR/TTS hay toàn pipeline NPU.

## 4. Kết nối và chép gói tại campus

PowerShell trên laptop, thay đường dẫn, tài khoản và IP bằng giá trị thật:

```powershell
$pack = 'D:\IBINU\Contest\OneVoice\campus_8550_ready'
$py = 'D:\IBINU\Contest\OneVoice\DuoVoice\myenv\Scripts\python.exe'
& $py "$pack\source\DuoVoice\campus_8550\campus.py" verify --pack $pack
ssh <tai-khoan-BTC>@<IP-box>
```

Gõ lệnh SSH sau khi thay placeholder. Có thể dùng ADB dự phòng theo PDF:

```powershell
adb devices
adb shell
```

Gói có sẵn `bootstrap\windows\adb.exe` và hai DLL đi kèm; menu tự dùng nếu PATH chưa có ADB. Khi thao tác thủ công có thể gọi file này bằng đường dẫn đầy đủ. Console micro-USB trên Ubuntu host: `sudo minicom -D /dev/ttyACM0 -b 115200` theo user guide, chỉ dùng khi cần hỗ trợ.

Chép gói qua SSH/SCP sau khi biết IP/tài khoản. Script yêu cầu thư mục đích mới:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$pack\transfer.ps1" -Pack $pack -Python $py -DeviceHost IP_THAT -DeviceUser TAI_KHOAN_THAT
```

`ExecutionPolicy Bypass` chỉ áp dụng tiến trình PowerShell này. Nếu chuyển bị gián đoạn, dùng thư mục mới qua `-RemoteDirectory /data/duovoice_campus_8550_retry`; không xóa dữ liệu box. Có thể chép bằng `adb push` vào thư mục riêng nếu SSH không dùng được.

## 5. Khảo sát và cài môi trường trên box

Các lệnh Bash sau chạy trên box, với đường dẫn mặc định của script chuyển gói:

```bash
cd /data/duovoice_campus_8550
python3 source/DuoVoice/campus_8550/campus.py verify --pack .
python3 source/DuoVoice/campus_8550/campus.py probe --validate-dsp --output results/box_before.json
cat /etc/os-release
python3 --version
```

Probe chỉ khảo sát và chạy validator, không sửa cấu hình. Nó giữ exit code/stdout/stderr, kể cả thiếu công cụ. Hai lệnh kiểm tra DSP trong user guide:

```bash
snpe-platform-validator --runtime dsp
qnn-platform-validator --backend dsp --testBackend
```

Nếu thiếu runtime hoặc validator lỗi, giữ log rồi nhờ kỹ thuật viên hỗ trợ trước khi đo NPU. Có thể tiếp tục phần CPU nếu môi trường cho phép.

Tạo venv riêng, dùng Python đang có:

```bash
bash setup_box.sh python3
.venv/bin/python -m pip check
.venv/bin/python source/DuoVoice/campus_8550/campus.py probe --output results/box_after.json
```

Script chỉ chấp nhận Linux aarch64 và Python 3.10/3.12, cài offline bằng lock có hash. Nếu máy dùng Python 3.12 riêng, truyền đúng đường dẫn thay `python3`. Không thay `/usr/bin/python3`. Nếu thiếu `venv`, `libportaudio2`, ALSA hoặc thư viện hệ thống, ghi lỗi và nhờ kỹ thuật viên cung cấp package tương ứng. `soundfile`/Piper wheels đã mang theo native code, nhưng import tại chỗ mới kiểm chứng được ABI. Không dùng `sudo pip`.

## 6. Chạy model thật, sau đó toàn pipeline CPU

Thử component nhỏ trước:

```bash
.venv/bin/python source/DuoVoice/campus_8550/component.py --model deployment/piper_vi_vocoder/model.onnx --data deployment/piper_vi_vocoder --backend cpu --output results/piper_cpu_01
.venv/bin/python source/DuoVoice/campus_8550/component.py --model deployment/asr_encoder/model.onnx --data deployment/asr_encoder --backend cpu --output results/asr_cpu_01
```

Xem `report.json`: `passed`, parity, providers, warm-up và thời gian các lượt. Đây là phép đo component trên tensors đã chuẩn bị từ dữ liệu thật, không chứng minh chất lượng lời dịch.

Chạy pipeline trên bộ audio cố định (2 input mỗi chiều, có thêm warm-up tách riêng):

```bash
.venv/bin/python source/DuoVoice/campus_8550/campus.py pipeline --pack . --context campus --limit 2 --mode manual --output results/pipeline_manual_01
.venv/bin/python source/DuoVoice/campus_8550/campus.py pipeline --pack . --context campus --limit 2 --mode auto --output results/pipeline_auto_01
```

Chạy manual trước để giảm thời gian chẩn đoán. Runner giữ nguyên pipeline thật, dùng log trace sẵn có, yêu cầu offline, tắt TTS cache, lưu WAV đầu ra và đo RSS theo mẫu. Nó chặn Python socket trong process con; không coi đó là bằng chứng máy đã ngắt mạng vật lý.

Mỗi lần dùng output mới. Xem `session/run_metadata.json`, `input_results.jsonl`, `utterance_timings.jsonl`, `output_audio/`, `measurement/measurement.json`, stdout/stderr. Status phải `complete`; mọi input lỗi vẫn được giữ. Chỉ tăng `--limit` sau khi smoke test đạt và còn thời gian.

So sánh với PC bằng cùng manifest và cùng mode/limit. Không cộng profile các model thành thời gian phản hồi toàn app. Kết quả PC được tạo bằng `--context pc`, không đổi nhãn thành campus.

## 7. DSP/NPU: thực hiện khi runtime đã được xác minh

**Nhánh QNN EP:** chỉ dùng khi box có ONNX Runtime được build với QNN và backend ARM64 đúng SDK. Không cài đè CPU wheel nếu chưa có môi trường riêng và phương án quay lại.

```bash
.venv/bin/python source/DuoVoice/campus_8550/component.py --model deployment/piper_vi_vocoder/model.onnx --data deployment/piper_vi_vocoder --backend qnn --backend-library /DUONG_DAN_THAT/libQnnHtp.so --output results/piper_qnn_01
```

Phải thay đường dẫn thật. Runner từ chối thiếu QNN, CPU fallback, lỗi parity hoặc profile không chứng minh node chạy QNN. Model FP32 có thể không được phiên bản HTP đó hỗ trợ; giữ lỗi, không gọi là đã chạy NPU. Muốn dùng model lượng tử hóa cần metadata/reference phù hợp và kiểm tra lại chất lượng.

**Nhánh SNPE theo hệ sinh thái trong user guide:** dùng QAIRT/SNPE host converter đúng phiên bản, đọc `docs/QAIRT-Docs/index.html` đi kèm SDK. `deployment/*/raw/` đã có calibration/evaluation riêng và `tensor_spec.json`; `cal.txt` dùng calibration, `eval.txt` chỉ dùng đánh giá. Chạy tool từ thư mục `raw` để đường dẫn tương đối đúng. Cả hai component được chọn có input float32; không tự đổi kiểu tensor.

Quy trình: ONNX → DLC → quantize với calibration → chạy `snpe-net-run --use_dsp` với evaluation → lưu runtime log/profile → đối chiếu output với `reference.npz`. Tên/flag converter, quantizer, graph prepare phải kiểm tra bằng `--help` của SDK đã cấp. Không tái sử dụng compiled context Galaxy S23 như artifact chắc chắn chạy QCS8550. Xem quy trình có điều kiện trong `SDK_WORKFLOW_VI.md` tại `source/DuoVoice/campus_8550`.

## 8. Mic/loa và minh chứng

Chỉ thử sau khi replay đạt. Liệt kê thiết bị rồi dùng CLI hiện có:

```bash
cd source/DuoVoice
../../.venv/bin/python app.py --list-devices
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 DUOVOICE_ALLOW_ONLINE_TTS=0 ../../.venv/bin/python app.py --pair auto --mic-device ID_MIC_THAT
```

**Đường dẫn venv từ `source/DuoVoice` là `../../.venv/bin/python`**. Chọn ID mic thật, dùng tai nghe, nói luân phiên. Không bật beamforming, AEC delay hay barge-in khi chưa hiệu chuẩn. CLI này là thử vận hành trực tiếp; lưu video/ghi chú quan sát, không tự gán completed từ replay. Nếu cần đo playback trên WAV, thêm `--playback` vào lệnh pipeline trong một phiên riêng.

Video nên cho thấy box, kết nối, lệnh chạy, backend/log và một ca mỗi chiều. Giữ ca lỗi bên cạnh ca tốt. Ghi rõ âm thanh được sinh trên CPU hay phần nào chạy DSP; không suy ra acoustic full-duplex từ luồng thu/phát phần mềm.

## 9. Ca 3 giờ và lấy kết quả

| Phút | Công việc |
|---|---|
| 0–20 | Kết nối, probe, validator, xác nhận cấu hình với kỹ thuật viên |
| 20–50 | Cài venv riêng, component CPU và một WAV |
| 50–100 | Component DSP/NPU nếu runtime/SDK đủ điều kiện |
| 100–145 | Pipeline manual/auto, mic/loa nếu đã sẵn sàng |
| 145–165 | Chạy lại phép đo cố định, quay minh chứng |
| 165–180 | Chép kết quả về laptop, mở kiểm tra và bàn giao |

Nếu lỗi NPU: giữ raw log, tiếp tục CPU và đo component hợp lệ. Nếu pipeline lỗi: giữ input/error, không sửa reference để tạo kết quả đạt.

PowerShell trên laptop:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$pack\collect.ps1" -DeviceHost IP_THAT -DeviceUser TAI_KHOAN_THAT -Output 'D:\IBINU\Contest\OneVoice\campus_results_01'
```

Nếu đã đổi thư mục remote, truyền cùng `-RemoteDirectory`. Mở JSON, WAV và video trên laptop trước khi rời campus. Ghi lại phiên bản OS/SDK, commit/hash, model, mode, số input, lỗi và giới hạn. Không tự dọn thư mục của đội khác hoặc thay cấu hình chung. Sau buổi test, dùng công cụ phân tích hiện có để tổng hợp và chấm chất lượng; điểm chưa đánh giá để pending.

## 10. Tạo lại gói từ repo

Tại `DuoVoice`, sau khi chuẩn bị assets:

```powershell
.\myenv\Scripts\python.exe campus_8550\campus.py build --assets .system_generated\campus8550_prepared --output ..\campus_8550_ready_NEW
```

Lệnh từ chối ghi đè gói cũ; ghi manifest mới cho source/model/data/dependency. Không đổi source/model trong gói đã seal. Muốn sửa, tạo build mới và chạy lại baseline tương ứng.
