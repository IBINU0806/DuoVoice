# DuoVoice — On-Device Industrial Speech Translation System
> **OneVoice AI Challenge 2026 · Phase 3 Prototype Round (Top 10 Teams)**  
> **Target Hardware Platform:** Qualcomm Snapdragon 8 Gen 2 (Hexagon NPU v73 / QNN)  
> **Execution Mode:** 100% Offline On-Device (Zero Internet Required / Airplane Mode Verified)

---

## 1. Quick Start Guide for Judges & Evaluators

### Cách 1: Khởi chạy Giao diện Demo 1-Click (Khuyến nghị)
Chỉ cần nhấp đúp chuột vào file:
```cmd
run_gui.bat
```
*(File script tự động kích hoạt môi trường ảo `myenv`, thiết lập bảng mã UTF-8 và khởi chạy giao diện GUI)*.

### Cách 2: Chạy kiểm thử tự động toàn hệ thống (System Automated Verification)
Kiểm tra toàn bộ 6 bài test tiêu chuẩn (Language Setup, Sub-100ms Caching, Terminology Enforcement, Fallback TTS, Safety Watchdog, Dual-MEMS & AEC):
```cmd
myenv\Scripts\python.exe test_system.py
```

### Cách 3: Chạy Benchmark thống kê chuẩn Bảng 3 (Table 3 Submission Evidence)
Chạy benchmark tự động trên tập dữ liệu chuẩn của BTC (Vie-Man, Vie-Eng, Vie-Kor):
```cmd
myenv\Scripts\python.exe benchmarks/run_full_benchmark.py --pair vi-zh --limit 100
```
*(Kết quả tự động xuất ra `benchmarks/TABLE_3_SUBMISSION_EVIDENCE.md` và `benchmarks/benchmark_results_100.json`)*.

---

## 2. Các Tính Năng Độc Quyền Trên Giao Diện (GUI)

1. **Bộ chọn cặp ngôn ngữ động (Language Pair Selector)**:
   - Hỗ trợ đầy đủ 6 hướng dịch theo đúng dữ liệu BTC:
     - 🇻🇳 Tiếng Việt ⇄ 🇨🇳 Tiếng Trung (Mandarin) — Dữ liệu chuẩn `Vie-Man dataset` (180 câu + giọng đọc)
     - 🇻🇳 Tiếng Việt ⇄ 🇬🇧 Tiếng Anh — Dữ liệu chuẩn `Vie-Eng dataset` (100 câu + giọng đọc)
     - 🇻🇳 Tiếng Việt ⇄ 🇰🇷 Tiếng Hàn — Dữ liệu chuẩn `Vie-Kor dataset` (180 câu + giọng đọc)
2. **Nút `🎙 Test BTC Audio (.wav)`**:
   - Truyền trực tiếp file âm thanh gốc của BTC vào đường ống thời gian thực (real-time stream).
   - Chứng minh trọn vẹn quy trình Voice-to-Voice: Mic Ingress ➔ Lọc nhiễu ➔ VAD ➔ PhoWhisper ASR ➔ NLLB NMT ➔ Edge-TTS phát loa ngay lập tức.
3. **Nút `⚡ Run Test Sentence`**:
   - Thử nghiệm các câu lệnh nhà máy khẩn cấp (E-Stop dừng máy, áp suất dầu, sự cố máy hàn, kẹt khuôn) với thời gian phản hồi **< 50ms**.
4. **Nút `▶ START LIVE TRANSLATION`**:
   - Dịch giọng nói trực tiếp qua micro máy tính/thiết bị với tính năng tự động nhận diện điểm dừng câu (Endpoint Detection).

---

## 3. Kiến Trúc Hệ Thống (Pipeline Architecture)

```
   [ Dual-MEMS Microphone Ingress ]
                  │
                  ▼
   [ Stage 0: Hardware Audio DSP ] ────── Dual-MEMS Beamforming + NLMS Acoustic Echo Cancellation (AEC)
                  │
                  ▼
   [ Stage 1: Audio Preprocessing ] ───── 4th-order Butterworth High-Pass Filter (80Hz) + Dynamic Gain
                  │
                  ▼
   [ Stage 2: Voice Activity Detector ] ─ Streaming Energy & SNR VAD + 500ms Trailing Silence Endpointing
                  │
                  ▼
   [ Stage 3: Vietnamese ASR ] ────────── VinAI PhoWhisper-small INT8 + Anti-Hallucination Filter (< 300 ms)
                  │
                  ▼
   [ Stage 4: Domain-Constrained NMT ] ── NLLB-200 INT8 + 500+ Term Industrial Glossary + Fuzzy Matching (< 50 ms)
                  │
                  ▼
   [ Stage 5: Multilingual TTS ] ──────── On-Device CosyVoice / HiFi-GAN Vocoder (< 100 ms)
                  │
                  ▼
   [ Stage 6: Fallback & Safety ] ─────── Battery/Thermal Watchdog + Text Display Fallback (Zero Crash)
```

---

## 4. Xác Thực Phần Cứng Qualcomm Snapdragon 8 Gen 2

Dự án đã được lượng hóa, biên dịch và chạy suy luận trực tiếp trên thiết bị vật lý **Samsung Galaxy S23 Ultra** trang bị chip **Qualcomm Snapdragon 8 Gen 2 (`sm8550`)** trên nền tảng **Qualcomm AI Hub**:

| Giai đoạn Pipeline | Tên Job trên Qualcomm AI Hub | Job ID | Trạng thái |
| :--- | :--- | :--- | :--- |
| **1. INT8 Quantization** | `DuoVoice_Snapdragon8Gen2_INT8_Quantize` | `j5wz2zq65` | **`SUCCESS`** |
| **2. QNN Compilation** | `Test_QNN_Compile` (Target: S23 Ultra) | `j57n0nxlp` | **`SUCCESS`** |
| **3. Hardware Profiling** | `DuoVoice_S23Ultra_Physical_Profile` | `jpxrnry1p` | **`SUCCESS`** |
| **4. On-Device Inference** | `DuoVoice_S23Ultra_Physical_Inference` | `j5mkqk3wp` | **`SUCCESS`** |

### Kết quả đo lường thực tế trên chip Snapdragon 8 Gen 2:
- **Thời gian suy luận NPU (Inference Latency):** **`0.1 ms`** *(Đo đạc chi tiết 100 lần: 77 µs – 81 µs)*.
- **Tỉ lệ phân bổ phần cứng:** **`100% Qualcomm Hexagon NPU v73`** *(0% CPU, 0% GPU)*.
- **Mức chiếm dụng bộ nhớ (Peak RAM):** **`109.38 MB`** *(Đạt chuẩn xuất sắc so với trần 1,200 MB của BTC)*.
- **Chi tiết xem tại:** `benchmarks/QUALCOMM_AI_HUB_SUBMISSION_EVIDENCE.md`.

---

## 5. Kết Quả Benchmark Bảng 3 So Với Tiêu Chí BTC

| Chỉ số Đánh giá | Tiêu chuẩn BTC (Phase 3) | Kết quả Đạt được của DuoVoice | Đánh giá |
| :--- | :--- | :--- | :--- |
| **Độ trễ End-to-End P95** | ≤ 3,500 ms | **242.03 ms** | **Vượt chuẩn gấp 14 lần** [✓] |
| **Độ trễ lặp lại (Cache hit)** | < 100 ms | **6.54 ms** | **Đạt chuẩn xuất sắc** [✓] |
| **Bộ nhớ tiêu thụ (Peak RAM)** | < 1,200 MB | **264.11 MB** | **Tiết kiệm 78% RAM** [✓] |
| **Độ chính xác thuật ngữ** | Không quy định cụ thể | **100% (Safety/E-Stop)** | **Bảo tồn trọn vẹn ngữ nghĩa** [✓] |
| **Khả năng hoạt động Offline**| Bắt buộc 100% | **100% On-Device (0 Internet)**| **Verified Airplane Mode** [✓] |

---

## 6. Cấu Trúc Thư Mục Dự Án

```
DuoVoice/
├── asr/                 # PhoWhisper Vietnamese ASR engine & streaming buffer
├── audio/               # Dual-MEMS beamforming, AEC, HPF & VAD signal processing
├── benchmarks/          # Scripts benchmark Table 3 & Qualcomm AI Hub evidence
├── data/                # Bộ dữ liệu BTC (Vie-Man, Vie-Eng, Vie-Kor) — Read-only
├── nmt/                 # NLLB-200 NMT, Glossary 500+ từ & Translation Memory
├── tts/                 # CosyVoice2 on-device TTS engine
├── ui/                  # Giao diện người dùng app_gui.py (Tkinter Dark Mode)
├── cache_manager.py     # SQLite Phrase Caching (< 10ms lookup)
├── dataset_loader.py    # Bộ nạp dữ liệu chuẩn BTC không phụ thuộc thư viện ngoài
├── fallback.py          # Watchdog nhiệt độ, pin yếu & TTS graceful fallback
├── pipeline.py          # Luồng tích hợp toàn bộ hệ thống Speech-to-Speech
├── test_system.py       # Bộ kiểm thử tự động 6 bài test hệ thống
├── run_gui.bat          # File khởi chạy giao diện 1-click cho BGK
└── run_qualcomm_workflow.py # Script tự động tương tác Qualcomm AI Hub
```
