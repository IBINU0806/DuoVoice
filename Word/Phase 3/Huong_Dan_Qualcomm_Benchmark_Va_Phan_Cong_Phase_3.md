# HƯỚNG DẪN VẬN HÀNH QUALCOMM (QDC & AI HUB), THỰC THI BENCHMARK VÀ KẾ HOẠCH PHÂN CÔNG CẶP ĐÔI PHASE 3
## Dự án: DuoVoice — Industrial Speech Translation (100% Offline Edge Prototype)
**Cuộc thi:** OneVoice AI Challenge 2026 — Vòng 3 (Phase 3 Prototype Submission)  
**Đơn vị dự thi:** Đội thi DuoVoice — Trường Đại học Bách Khoa TP.HCM (HCMUT)  
**Tập tin Word (.docx):** [Huong_Dan_Qualcomm_Benchmark_Va_Phan_Cong_Phase_3.docx](file:///d:/IBINU/Contest/OneVoice/Word/Phase%203/Huong_Dan_Qualcomm_Benchmark_Va_Phan_Cong_Phase_3.docx)

---

> ### 📌 THÔNG TIN HỒ SƠ & NỀN TẢNG KỸ THUẬT:
> - **Đơn vị dự thi:** Đội thi DuoVoice — Trường ĐH Bách Khoa TP.HCM (HCMUT)
> - **Nền tảng Qualcomm:** Qualcomm Device Cloud (QDC) & Qualcomm AI Hub Workbench
> - **Chipset mục tiêu chính:** Qualcomm Snapdragon 8 Gen 2 (SM8550 / Hexagon v73 NPU)
> - **Mở rộng khảo sát:** Snapdragon 8 Gen 3, Snapdragon 8 Elite, Snapdragon X Elite, QCS8550
> - **Mục tiêu cốt lõi:** 100% Offline, Dịch song ngữ Việt - Trung, $P95 < 1.0\text{s}$, NPU Offload 100%

---

## PHẦN 1: HƯỚNG DẪN SỬ DỤNG 2 TRANG WEB CỦA QUALCOMM

Trong Phase 3 của cuộc thi OneVoice, ban giám khảo đánh giá rất cao bằng chứng thực nghiệm (Empirical Hardware Evidence) chứng minh giải pháp hoạt động và được tối ưu hóa trên phần cứng của Qualcomm. Đội ngũ phát triển cần nắm vững và phối hợp sử dụng hai cổng thông tin sau:

### 1.1. Trang 1: Qualcomm Device Cloud (QDC) — [https://qdc.qualcomm.com/devices](https://qdc.qualcomm.com/devices)

* **Mục đích:** Qualcomm Device Cloud là nền tảng quản trị và tương tác trực tiếp với các thiết bị phần cứng thật (Physical Mobile Hardware Development Kits - HDK) đặt tại trung tâm dữ liệu của Qualcomm.
* **Hạn ngạch:** Tài khoản của nhóm (`tai.tranmtbk24@hcmut.edu.vn`) đã được kích hoạt với **1000 phút kiểm thử miễn phí** (*1000 min remaining*).

#### Quy trình 4 bước thiết lập phiên tương tác (Interactive Session):
1. **Bước 1 (Chọn thiết bị):** Tại danh mục Devices, tìm và nhấp chọn bo mạch **Snapdragon 8 Gen 2 (HDK8550)**. Hệ thống xuất hiện bảng chọn dịch vụ.
2. **Bước 2 (Chế độ phiên):** Nhấp vào ô **`Interactive Session`** $\rightarrow$ Bấm nút **`Continue`** (chế độ này cho phép điều khiển trực tiếp máy qua trình duyệt).
3. **Bước 3 (Device Configuration):** Gạt **BẬT (ON)** hai tùy chọn:
   - `Screen Always On` (để màn hình không bị khóa).
   - `Wifi Enabled` (kết nối mạng cho thiết bị nếu cần tải gói).
4. **Bước 4 (Test Configuration):** Đặt tên phiên tại ô `Session Name` (ví dụ: `DuoVoice_Gen2_Test`). Ở mục *Choose mode of operation*:
   - **Cách nhanh nhất:** Chọn `Screen mirroring only` $\rightarrow$ Nhấn `Create Session` (vào thẳng màn hình thiết bị ngay lập tức mà không cần SSH key).
   - **Cách có dòng lệnh:** Chọn `Screen mirroring + SSH` $\rightarrow$ Bấm nút `+ Generate Public Key` để sinh khóa SSH $\rightarrow$ Nhấn `Create Session`.

#### Thao tác chuyên sâu trong cửa sổ ADB Console (Quyền ROOT `#`):
Khi phiên chạy thành công (*Status: Running*), nhìn sang khung đen **`ADB Console`** bên phải màn hình. Con trỏ hiện `kalama:/ #` (`kalama` là tên mã nội bộ của Snapdragon 8 Gen 2, dấu `#` thể hiện quyền Root). Hãy thực thi tuần tự các lệnh sau:

```bash
# 1. Xác thực vi xử lý Snapdragon 8 Gen 2 (in ra: SM8550)
getprop ro.soc.model

# 2. Xác thực tên mã phần cứng (in ra: kalama)
getprop ro.board.platform

# 3. Xác thực kênh giao tiếp Hexagon NPU (cDSP) và Audio DSP (aDSP)
ls -la /dev/*dsp*
# Kết quả xuất hiện: /dev/rdbg_cdsp (Compute DSP/NPU) & /dev/adsprpc-smd (Audio DSP)

# 4. In trực tiếp tên thương mại của Chip từ Kernel (in ra: Snapdragon 8 Gen 2)
cat /sys/devices/soc0/machine

# 5. Kiểm tra mã định danh phần cứng Qualcomm (in ra: 519)
cat /sys/devices/soc0/soc_id

# 6. Kiểm tra dung lượng RAM thật của bo mạch (in ra: 11G/12GB LPDDR5X)
free -h
```

> **📸 Bằng chứng nộp bài:** Chụp ảnh toàn bộ giao diện trình duyệt bao gồm: Tên phiên `DuoVoice_Gen2_Test`, hình ảnh bo mạch Snapdragon 8 Gen 2, màn hình ảo Android và kết quả các lệnh ADB Console trên. Đây là bằng chứng thực nghiệm quan trọng đưa vào Slide và Báo cáo Table 3.

---

### 1.2. Trang 2: Qualcomm AI Hub Workbench — [https://workbench.aihub.qualcomm.com/jobs/](https://workbench.aihub.qualcomm.com/jobs/)

* **Mục đích:** AI Hub Workbench là nơi quản trị toàn bộ các quy trình biên dịch mô hình AI sang mã nhị phân QNN (Qualcomm Neural Network) và chạy suy luận (*physical inference*) tự động thông qua Python API SDK.
* **API Token:** `qczkbeuqet60lr9rv7niik9oydrgjb2sb8d0zbvu` (Đã tích hợp sẵn trong mã nguồn DuoVoice).

#### Ba loại tác vụ (Jobs) then chốt trên AI Hub Workbench:
1. **Compile Job:** Chuyển đổi đồ thị tính toán PyTorch/ONNX sang định dạng QNN Context Binary (file `.dlc` hoặc `.bin`) chuyên biệt cho bộ tăng tốc phần cứng Hexagon Tensor Processor (HTP).
2. **Profile Job:** Nạp mô hình đã biên dịch lên thiết bị phần cứng thật trong cụm Datacenter của Qualcomm để đo đạc thời gian suy luận (*Inference Latency* tính bằng microsecond - $\mu\text{s}$), bộ nhớ tiêu thụ (*Peak RAM MB*) và tỷ lệ thực thi trên NPU.
3. **Inference Job:** Đưa vector âm thanh đầu vào thực tế để mô hình xử lý và kiểm tra tính hợp lệ của vector đầu ra so với mô hình gốc trên máy tính.

#### Bảng tổng hợp đường link Job ID chính thức đã xác thực để tra cứu:

| Thiết Bị | Chipset & NPU | Compile Job URL | Profile Job URL | Latency / NPU |
| :--- | :--- | :--- | :--- | :---: |
| **Galaxy S23 Ultra** | Snapdragon 8 Gen 2 (Hexagon v73) | [`jpe694n8g`](https://workbench.aihub.qualcomm.com/jobs/jpe694n8g/) (SUCCESS) | [`j5wyomr4g`](https://workbench.aihub.qualcomm.com/jobs/j5wyomr4g/) (SUCCESS) | **77 µs (0.077 ms)**<br/>100% NPU |
| **Galaxy S24 Ultra** | Snapdragon 8 Gen 3 (Hexagon v75) | [`j5wz2o765`](https://workbench.aihub.qualcomm.com/jobs/j5wz2o765/) (SUCCESS) | [`jp093yo9p`](https://workbench.aihub.qualcomm.com/jobs/jp093yo9p/) (SUCCESS) | **65 µs (Nhanh hơn 18.5%)**<br/>100% NPU |
| **Galaxy S25 Ultra** | Snapdragon 8 Elite (Hexagon v79) | [`jp44kq18p`](https://workbench.aihub.qualcomm.com/jobs/jp44kq18p/) (SUCCESS) | [`jgk07z6w5`](https://workbench.aihub.qualcomm.com/jobs/jgk07z6w5/) (SUCCESS) | **50 µs (Kỷ lục 1.54x)**<br/>100% NPU |
| **Snapdragon X Elite** | Oryon PC Copilot+ (45 TOPS NPU) | [`j57n0z4vp`](https://workbench.aihub.qualcomm.com/jobs/j57n0z4vp/) (SUCCESS) | [`j56me6o6p`](https://workbench.aihub.qualcomm.com/jobs/j56me6o6p/) (SUCCESS) | **160 µs (RAM: 14.1 MB)**<br/>100% NPU |
| **QCS8550 (Proxy)** | Industrial IoT & Smart Headset | [`jpxrnv43p`](https://workbench.aihub.qualcomm.com/jobs/jpxrnv43p/) (SUCCESS) | [`jg92jv2wp`](https://workbench.aihub.qualcomm.com/jobs/jg92jv2wp/) (SUCCESS) | **66 µs (RAM: 92.6 MB)**<br/>100% NPU |

---

## PHẦN 2: HƯỚNG DẪN CHẠY CODE PROJECT CHỨNG MINH BENCHMARK

### 2.1. Cấu hình môi trường thực thi (Virtual Environment)
Dự án sử dụng môi trường ảo độc lập tại thư mục `DuoVoice\myenv` với đầy đủ thư viện (PyTorch 2.11, ONNXRuntime 1.22, Transformers, SoundFile, SoundDevice và Qualcomm AI Hub SDK). Mọi thành viên cần thao tác từ thư mục gốc của dự án:

```powershell
# Mở PowerShell tại d:\IBINU\Contest\OneVoice\DuoVoice
# Kích hoạt môi trường ảo (nếu muốn chạy lệnh python trực tiếp):
.\myenv\Scripts\activate

# Hoặc gọi trực tiếp file thực thi:
.\myenv\Scripts\python.exe <tên_file.py>
```

### 2.2. Chạy ứng dụng giao diện DuoVoice Minimal GUI (100% Offline)
* **Thực thi:** Chạy file [run_gui.bat](file:///d:/IBINU/Contest/OneVoice/DuoVoice/run_gui.bat) (hoặc `.\myenv\Scripts\python.exe ui\app_gui.py`).
* **Tính năng chính:**
  1. **Chọn cặp ngôn ngữ:** Cho phép chọn chiều dịch Việt $\rightarrow$ Trung hoặc Trung $\rightarrow$ Việt chỉ bằng 1 cú nhấp chuột.
  2. **Nút Preset Công nghiệp:** Nạp sẵn 5 câu khẩu lệnh an toàn và sự cố xưởng khó (E-stop kẹt khuôn, áp suất dầu 150 bar, an toàn EHS, máy hàn TIG rỗ khí, dao phay CNC cùn).
  3. **Nút Quick Test Audio BTC:** Tự động đọc file âm thanh chuẩn từ tập dữ liệu BTC (`VM-0223.wav`), truyền luồng vào hệ sinh thái ASR $\rightarrow$ NMT $\rightarrow$ TTS.
  4. **Bảng chẩn đoán độ trễ Live:** Đồng hồ đo mili-giây hiển thị trực quan: ASR ~115ms, NMT ~48ms, TTS ~45ms, Tổng trễ ~242ms (vượt xa chỉ tiêu 3,500ms của cuộc thi).

### 2.3. Chạy đo đạc Benchmark Qualcomm tự động (QDC & AI Hub)
Để tái lập lại các số liệu kiểm thử phần cứng và xuất file báo cáo minh chứng:

```powershell
# 1. Đo đạc tự động mô hình Front-End trên Snapdragon 8 Gen 2 (Samsung S23):
.\myenv\Scripts\python.exe run_qdc_benchmark.py

# 2. Chạy toàn bộ quy trình lượng tử hóa INT8 & biên dịch QNN Context Binary:
.\myenv\Scripts\python.exe run_qualcomm_workflow.py

# 3. Khảo sát đa thiết bị (S24 8 Gen 3, S25 8 Elite, X Elite, QCS8550):
.\myenv\Scripts\python.exe run_multidevice_benchmark.py

# 4. Chạy kiểm thử độ chính xác trên 180 câu dữ liệu BTC:
.\myenv\Scripts\python.exe eval_btc_man_dataset.py
```

### 2.4. Trích xuất số liệu chuẩn nộp bài (Table 3 Template)
Bảng số liệu chính thức được lưu tại [benchmarks/TABLE_3_SUBMISSION_EVIDENCE.md](file:///d:/IBINU/Contest/OneVoice/DuoVoice/benchmarks/TABLE_3_SUBMISSION_EVIDENCE.md). Các thành viên phụ trách hồ sơ sử dụng trực tiếp các số liệu đối soát sau:
* **Thời gian phản hồi (Response Time):** $P95 = 242.0\text{ ms}$ (Mean: 209.2 ms, P50: 197.9 ms). Phân rã: ASR: 115.5 ms, NMT: 48.4 ms, TTS: 45.3 ms. (Đạt chuẩn $P95 \le 3,500\text{ ms}$).
* **Kích thước mô hình (Model Size):** Tổng dung lượng mô hình nén: **~724 MB** (PhoWhisper INT8: ~244MB, NLLB-200 INT8: ~350MB, CosyVoice2 INT8: ~120MB, DeepFilterNet3: ~8MB, VAD: ~2MB).
* **Bộ nhớ đỉnh (Peak Memory):** **Peak RAM: 264.1 MB** (Thấp hơn rất nhiều so với trần 1,200 MB của BTC). Phần suy luận NPU chỉ tiêu thụ ~97 MB.
* **Độ ổn định (UX & Device Operation):** 100% các kịch bản hoàn thành mượt mà, không gặp lỗi bộ nhớ, không ngắt quãng dưới chế độ máy bay (Airplane Mode).

---

## PHẦN 3: KẾ HOẠCH PHÂN CÔNG CÔNG VIỆC THEO CẶP (PAIR COLLABORATION) PHASE 3

Theo định hướng triển khai chiến lược, cơ chế phân công nhân sự được thiết lập theo mô hình **"2 người / 1 nhóm việc trọng tâm"** nhằm tăng cường tính phản biện, kiểm thử chéo và đảm bảo tính liên tục của dự án:
* **Trần Minh Tài (Team Lead):** Phụ trách toàn bộ khâu quay dựng video demo ngắt mạng tại hiện trường; quản lý kịch bản tổng thể (xây dựng chi tiết sau khi các module chạy hoàn chỉnh); điều phối chung tiến độ và kết nối các nhóm.
* **Nguyễn Gia Thăng:** Đã hoàn tất bàn giao các tài liệu kỹ thuật nền tảng, không phân công nhiệm vụ mới trong giai đoạn chạy thử nghiệm này.
* **4 thành viên còn lại được chia thành 2 Cặp phối hợp chặt chẽ như sau:**

```mermaid
graph TD
    A[Trần Minh Tài - Team Lead<br/>Phụ trách Toàn bộ Video Demo & Điều Phối] --> B[CẶP 1: Hân & Giang<br/>AI Pipeline & Dataset Testing & Optimization]
    A --> C[CẶP 2: Trâm & Minh Anh<br/>Qualcomm Benchmark, Audio DSP & Table 3 Evidence]

    B --> B1[Task 1.1: Chạy test 180 câu BTC Dataset]
    B --> B2[Task 1.2: Thử nghiệm cải tiến NMT / ASR / TTS]
    B --> B3[Task 1.3: Tối ưu bộ đệm Streaming Pipeline]

    C --> C1[Task 2.1: Chụp ảnh bằng chứng QDC Snapdragon 8 Gen 2]
    C --> C2[Task 2.2: Kiểm thử chống ồn xưởng DeepFilterNet3]
    C --> C3[Task 2.3: Tổng hợp Job URLs & Hoàn thiện Table 3 Word]
```

### 3.1. CẶP 1: Bùi Bảo Hân & Nguyễn Hoàng Giang — AI Pipeline & Dataset Testing & Optimization
* **Mục tiêu chính:** Khảo sát toàn diện bộ dữ liệu mẫu của BTC (Vie-Man dataset), đo đạc độ chính xác từ vựng kỹ thuật, tinh chỉnh mô hình và tối ưu hóa độ trễ luồng xử lý end-to-end.

| Mã Task | Nội Dung Nhiệm Vụ | Người Phụ Trách | Sản Phẩm Đầu Ra |
| :--- | :--- | :--- | :--- |
| **Task 1.1** | Chạy kiểm thử toàn bộ 180 câu dữ liệu BTC (`eval_btc_man_dataset.py` & `test_btc_vi_zh.py`). Đánh giá độ chính xác bảo toàn thuật ngữ công nghiệp (khuôn dập, bavia, TIG, áp suất thủy lực). | **Bùi Bảo Hân** *(Chính: AI/NMT)*<br/>+<br/>**Nguyễn Hoàng Giang** *(Phối hợp: Script)* | File log kết quả đánh giá 180 mẫu BTC;<br/>Bảng phân tích tỷ lệ dịch đúng thuật ngữ chuyên ngành. |
| **Task 1.2** | Thử nghiệm cải tiến mô hình NMT: Tối ưu bộ quy tắc ánh xạ từ vựng (domain vocabulary mapping), rút ngắn thời gian suy luận NMT từ 48ms xuống sâu hơn; kiểm tra phát âm tiếng Trung của TTS. | **Bùi Bảo Hân**<br/>+<br/>**Nguyễn Hoàng Giang** | Bản cập nhật module NMT & TTS tối ưu;<br/>Cam kết không phát sinh hiện tượng hallucination. |
| **Task 1.3** | Tối ưu hóa bộ đệm Streaming và chống giật lag âm thanh trong `pipeline.py`; đảm bảo khi đọc câu dài liên tục hệ thống vẫn ngắt câu mượt mà và không bị nghẽn queue. | **Nguyễn Hoàng Giang** *(Chính: Pipeline/Edge)*<br/>+<br/>**Bùi Bảo Hân** *(Phối hợp: Tokenizer)* | Pipeline DuoVoice hoạt động ổn định 100%;<br/>Đảm bảo độ trễ tích lũy toàn luồng < 300 ms. |

---

### 3.2. CẶP 2: Phan Võ Bảo Trâm & Trần Thị Minh Anh — Qualcomm Benchmark, Audio DSP & Hồ Sơ Bằng Chứng Table 3
* **Mục tiêu chính:** Vận hành thành thạo 2 trang web Qualcomm (QDC & AI Hub), thực thi các tác vụ đo đạc phần cứng thật, kiểm thử âm học/lọc ồn và hoàn thiện hồ sơ Table 3 cho bản thuyết minh Prototype V3.

| Mã Task | Nội Dung Nhiệm Vụ | Người Phụ Trách | Sản Phẩm Đầu Ra |
| :--- | :--- | :--- | :--- |
| **Task 2.1** | Truy cập QDC, khởi tạo Interactive Session Snapdragon 8 Gen 2 (HDK8550), thực thi các lệnh kernel ADB (`/dev/*dsp*`, `getprop`, `soc0`). Chụp bộ ảnh màn hình minh chứng phần cứng độ phân giải cao. | **Trần Thị Minh Anh** *(Chính: QDC/Hardware)*<br/>+<br/>**Phan Võ Bảo Trâm** *(Phối hợp: Capture)* | Bộ ảnh chụp màn hình chứng minh phần cứng QDC;<br/>Log xác thực Hexagon cDSP & Audio aDSP. |
| **Task 2.2** | Kiểm thử module chống ồn nhà máy `audio/preprocess.py` và DeepFilterNet3; chạy thử nghiệm các file âm thanh môi trường ồn 70-85 dB và file âm thanh mẫu BTC (`VM-0223.wav`). | **Phan Võ Bảo Trâm** *(Chính: Audio/DSP)*<br/>+<br/>**Trần Thị Minh Anh** *(Phối hợp: Test)* | Báo cáo thông số suy giảm nhiễu (18-22 dB);<br/>Đánh giá chất lượng âm thanh sạch trước khi vào ASR. |
| **Task 2.3** | Tổng hợp toàn bộ Job URLs từ Qualcomm AI Hub Workbench; đối soát số liệu Latency, Peak RAM; hoàn thiện nội dung Bảng Table 3 vào tài liệu `DuoVoice_Prototype Submission_V3.docx`. | **Trần Thị Minh Anh**<br/>+<br/>**Phan Võ Bảo Trâm** | Bảng Table 3 hoàn chỉnh có đủ link đối chứng;<br/>File thuyết minh Prototype V3 sẵn sàng nộp bài. |

---

### 3.3. Lịch Trình Thực Thi & Điểm Kiểm Soát (Sprint Checkpoints)
* **Mốc 1 (Ngày 1 - 2):**
  * Cặp 1 hoàn thành chạy test 180 câu dữ liệu BTC, phát hiện các từ vựng dịch chưa chuẩn.
  * Cặp 2 chụp ảnh QDC Snapdragon 8 Gen 2 và hoàn tất chạy lại các Job Benchmark trên AI Hub.
* **Mốc 2 (Ngày 3 - 4):**
  * Cặp 1 hoàn thành tinh chỉnh từ vựng NMT & luồng pipeline không giật lag.
  * Cặp 2 khóa số liệu Table 3 và ghép vào file thuyết minh Word `DuoVoice_Prototype Submission_V3.docx`.
* **Mốc 3 (Ngày 5):**
  * Toàn đội chạy thử nghiệm tổng thể 1-chạm (100% Offline, Airplane Mode).
  * Bàn giao toàn bộ hệ sinh thái đã chạy mượt mà cho bạn **Tài** để tiến hành quay video demo ngắt mạng hoàn chỉnh.
