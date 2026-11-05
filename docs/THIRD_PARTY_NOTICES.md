# THÔNG BÁO BẢN QUYỀN VÀ GIẤY PHÉP BÊN THỨ BA (THIRD-PARTY NOTICES)

**Dự án:** DuoVoice - OneVoice Phase 3 Prototype Submission  
**Thời điểm rà soát:** 02/11/2026 (Asia/Saigon)  

Tài liệu này ghi nhận thông tin giấy phép hiện có của các mô hình, dữ liệu và thư viện bên thứ ba trong gói nộp.

---

## 1. Các Mô Hình Trọng Số (AI Models)

### 1.1. PhoWhisper-small (Vietnamese ASR)
* **Tác giả / Tổ chức:** VinAI Research
* **Mô hình gốc:** `vinai/PhoWhisper-small` (Fine-tuned từ openai/whisper-small)
* **Giấy phép (License):** BSD-3-Clause License
* **Liên kết tham chiếu:** https://huggingface.co/vinai/PhoWhisper-small
* **Định dạng trong gói:** CTranslate2 INT8 (`models/ct2/phowhisper-small-int8/`)

### 1.2. Whisper-small (Mandarin ASR)
* **Tác giả / Tổ chức:** OpenAI
* **Mô hình gốc:** `openai/whisper-small`
* **Giấy phép (License):** Apache License 2.0
* **Liên kết tham chiếu:** https://huggingface.co/openai/whisper-small
* **Định dạng trong gói:** Hugging Face Safetensors FP32 (`models/hf/whisper-small/`)

### 1.3. NLLB-200-distilled-600M (Neural Machine Translation)
* **Tác giả / Tổ chức:** Meta AI (Fairseq)
* **Mô hình gốc:** `facebook/nllb-200-distilled-600M`
* **Giấy phép (License):** Creative Commons Attribution-NonCommercial 4.0 International (CC-BY-NC-4.0)
* **Liên kết tham chiếu:** https://huggingface.co/facebook/nllb-200-distilled-600M
* **Định dạng trong gói:** PyTorch FP32 Monolith (`models/hf/nllb-200-distilled-600M/`) và 3 phần LFS Transport Parts (`models/transport/nllb/`)
* **Thông tin model card:** `CC-BY-NC-4.0`; đối chiếu điều khoản gốc, không suy diễn quyền sử dụng từ mục đích nộp cuộc thi.

### 1.4. Piper TTS Voices (Speech Synthesis)
* **Tác giả / Tổ chức:** Rhasspy / Michael Hansen
* **Engine đóng gói:** metadata wheel `piper-tts==1.8.0` khai báo `GPL-3.0-or-later`. Xem bản metadata và license đi kèm tại `licenses/`; nhãn MIT của repository Piper cũ không mô tả wheel này.
* **Giọng tiếng Việt (`vi_VN-vais1000-medium`):**
  - Model Card: https://huggingface.co/rhasspy/piper-voices/blob/main/vi/vi_VN/vais1000/medium/MODEL_CARD
  - Dataset License: Creative Commons Attribution 4.0 International (CC BY 4.0)
* **Giọng tiếng Trung (`zh_CN-huayan-medium`):**
  - Model Card: https://huggingface.co/rhasspy/piper-voices/blob/main/zh/zh_CN/huayan/medium/MODEL_CARD
  - Dataset License: **Unknown** (ghi rõ theo model card gốc của tác giả)
  - **Lưu ý dự án:** Giọng Huayan được giữ nguyên cho mục đích đánh giá nguyên mẫu Phase 3. Trước khi thương mại hóa hoặc phân phối rộng rãi ngoài khuôn khổ cuộc thi, nhóm dự án sẽ thay thế bằng tập giọng có xuất xứ bản quyền thương mại rõ ràng.

---

## 2. Các Thư Viện Phần Mềm Chính (Libraries & Runtimes)

| Thư viện | Phiên bản | Giấy phép | Vai trò |
| :--- | :--- | :--- | :--- |
| **torch** | 2.11.0+cpu | BSD-3-Clause | Framework tính toán tensor trên CPU |
| **torchaudio** | 2.11.0+cpu | BSD-2-Clause | Xử lý tín hiệu âm thanh số |
| **transformers** | 5.15.0 | Apache-2.0 | Nạp kiến trúc Whisper và NLLB |
| **ctranslate2** | 4.8.4 | MIT | Engine suy luận ASR tối ưu hóa cao |
| **faster-whisper** | 1.2.1 | MIT | Backend ASR nhanh cho PhoWhisper |
| **onnxruntime** | 1.22.1 | MIT | Thực thi mô hình TTS Piper |
| **piper-tts** | 1.8.0 | GPL-3.0-or-later (wheel metadata) | Engine tổng hợp giọng nói ngoại tuyến |
| **sounddevice** | 0.5.5 | MIT | Giao tiếp PortAudio thu/phát âm thanh |
| **soundfile** | 0.14.0 | BSD-3-Clause | Đọc ghi tệp âm thanh (libsndfile) |
| **sentencepiece** | 0.2.2 | Apache-2.0 | Bộ tách từ (Tokenizer) của NLLB |
| **accelerate** | 1.14.0 | Apache-2.0 | Hỗ trợ nạp model tiết kiệm bộ nhớ |

