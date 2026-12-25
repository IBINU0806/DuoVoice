# Model ngoại tuyến

Git LFS lưu trọng số ASR, hai giọng Piper và ba phần NLLB. Chạy `git lfs pull` ở thư mục gốc rồi dùng `setup_offline.bat` trong DuoVoice để ghép NLLB. File `pytorch_model.bin` đầy đủ chỉ nằm trên máy.

Khi đã có môi trường Python, có thể kiểm tra và ghép lại bằng `.\myenv\Scripts\python.exe tools\prepare_models.py`.

## Cấu trúc runtime

```text
models/
├── ct2/phowhisper-small-int8/       # model.bin, config, vocabulary/tokenizer
├── hf/whisper-small/               # Whisper weights, tokenizer, processor
├── hf/nllb-200-distilled-600M/      # NLLB weights, tokenizer, sentencepiece
└── tts/
    ├── vi_VN-vais1000-medium.onnx
    ├── vi_VN-vais1000-medium.onnx.json
    ├── zh_CN-huayan-medium.onnx
    └── zh_CN-huayan-medium.onnx.json
```

Whisper/NLLB có thể dùng cache Hugging Face đã preload nếu thư mục `models/hf/...`
chưa có. Nếu đã có thư mục local nhưng thiếu file, hoàn thành việc tải trước khi chạy.
CT2 và Piper dùng các path trên. Đường dẫn khai báo trong `config.py`.

## Tự chuẩn bị model thay thế

Chỉ dùng các lệnh này trong một bản phát triển riêng nếu muốn thay model. Phiên bản khác có thể không khớp SHA-256 trong manifest và có thể ghi đè tệp đã tải bằng LFS. Chạy từ `DuoVoice/` sau khi cài `requirements.txt`. Trong terminal tải
model, bỏ offline flags nếu trước đó đã đặt:

```powershell
Remove-Item Env:HF_HUB_OFFLINE -ErrorAction SilentlyContinue
Remove-Item Env:TRANSFORMERS_OFFLINE -ErrorAction SilentlyContinue
.\myenv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='openai/whisper-small', local_dir='models/hf/whisper-small', allow_patterns=['*.json','*.txt','*.safetensors'])"
.\myenv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='facebook/nllb-200-distilled-600M', local_dir='models/hf/nllb-200-distilled-600M', allow_patterns=['*.json','*.model','pytorch_model.bin','model.safetensors'])"
.\myenv\Scripts\ct2-transformers-converter.exe --model vinai/PhoWhisper-small --output_dir models\ct2\phowhisper-small-int8 --quantization int8 --copy_files tokenizer.json preprocessor_config.json --low_cpu_mem_usage
New-Item -ItemType Directory -Force models\tts
curl.exe -L --fail -o models\tts\vi_VN-vais1000-medium.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/vi/vi_VN/vais1000/medium/vi_VN-vais1000-medium.onnx
curl.exe -L --fail -o models\tts\vi_VN-vais1000-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/vi/vi_VN/vais1000/medium/vi_VN-vais1000-medium.onnx.json
curl.exe -L --fail -o models\tts\zh_CN-huayan-medium.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/zh/zh_CN/huayan/medium/zh_CN-huayan-medium.onnx
curl.exe -L --fail -o models\tts\zh_CN-huayan-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/zh/zh_CN/huayan/medium/zh_CN-huayan-medium.onnx.json
```

NLLB weights hiện dùng khoảng 2,46 GB; Whisper khoảng 967 MB, PhoWhisper CT2 khoảng
248 MB, mỗi Piper voice khoảng 63 MB. Chuẩn bị thêm chỗ cho cache/conversion và
Python environment. Kiểm tra thay đổi bằng `git status` trước khi commit.

## Kiểm tra sau tải

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:DUOVOICE_ALLOW_ONLINE_TTS = '0'
.\myenv\Scripts\python.exe test_new_tts.py
.\myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 1 --output .system_generated\model_check.json
```

Theo dõi backend trong log/output. Ready của pipeline kiểm tra ASR/NMT và thử
cả hai voice TTS với cache tắt; thiếu backend speech sẽ báo lỗi khởi tạo.
Không đổi tên text placeholder
thành `.bin`, `.model` hay `.onnx` để vượt bước load.

## Workflow export tùy chọn

`models/deployment/` là artifact cục bộ cho Qualcomm/ONNX, bị ignore. Nó không phải
runtime PC đầy đủ; cần export model thật, calibration/evaluation và kiểm tra parity.
`language_manager.py` cùng một số API ONNX/QNN là compatibility/experimental;
thiếu deployment asset được báo lỗi, không tạo tokenizer hoặc weights giả.

## Nguồn và giấy phép

- [PhoWhisper-small](https://huggingface.co/vinai/PhoWhisper-small)
- [Whisper-small](https://huggingface.co/openai/whisper-small)
- [NLLB-200-distilled-600M](https://huggingface.co/facebook/nllb-200-distilled-600M)
- [Piper voices](https://huggingface.co/rhasspy/piper-voices)

Đọc model card/điều khoản tương ứng trước khi phân phối weights hoặc dùng ngoài
phạm vi thử nghiệm. Giấy phép engine và voice là hai phần riêng. Metadata của
wheel Piper 1.8.0 đã dùng khai báo `GPL-3.0-or-later`; tên repository Piper cũ
không tự quyết định giấy phép wheel hoặc voice hiện được sử dụng.
