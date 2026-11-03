# BẢNG TRA CỨU NHANH CÂU LỆNH KIỂM CHỨNG QUALCOMM DEVICE CLOUD (QDC)
> **Mục tiêu:** Kiểm chứng kết nối phần cứng Snapdragon 8 Gen 2 (SM8550 / KALAMA) và mô hình AI trên bo mạch thực tế.

---

## 📌 ĐIỀU KIỆN TIÊN QUYẾT
- **Cửa sổ PowerShell 1 (SSH Tunnel):** Đang chạy lệnh `ssh -i ... -L 5037:...` và giữ nguyên trạng thái kết nối ngầm.
- **Cửa sổ PowerShell 2:** Dùng để thực hiện các bước bên dưới.

---

## BƯỚC 1: VÀO SHELL CỦA THIẾT BỊ (TỪ WINDOWS POWERSHELL)

Chạy 2 lệnh sau tại PowerShell 2 trên máy tính:

```powershell
cd d:\IBINU\Contest\OneVoice\DuoVoice
.\adb.exe shell
```

👉 **Dấu hiệu thành công:** Con trỏ chuyển từ Windows (`PS D:\...>`) sang Linux Root của Snapdragon:
```bash
kalama:/ #
```
*(Trong đó `kalama` là tên mã phần cứng Snapdragon 8 Gen 2, dấu `#` là quyền Root Admin cao nhất).*

---

## BƯỚC 2: 5 CÂU LỆNH KIỂM CHỨNG BÊN TRONG THIẾT BỊ

Khi con trỏ đang ở dạng `kalama:/ #`, gõ tuần tự 5 lệnh sau:

### 1. Kiểm tra vi xử lý Snapdragon:
```bash
getprop ro.soc.model
```
- **Kết quả in ra:** `SM8550`
- **Ý nghĩa:** Chứng minh bo mạch đang chạy vi xử lý Qualcomm Snapdragon 8 Gen 2 thật.

### 2. Kiểm tra tên mã bo mạch phần cứng:
```bash
getprop ro.board.platform
```
- **Kết quả in ra:** `kalama`
- **Ý nghĩa:** Tên mã kiến trúc nội bộ của nền tảng Snapdragon 8 Gen 2.

### 3. In tên thương mại của Chip từ Linux Kernel:
```bash
cat /sys/devices/soc0/machine
```
- **Kết quả in ra:** `KALAMAP`
- **Ý nghĩa:** Định danh bo mạch phần cứng thực nghiệm (Qualcomm Mobile HDK).

### 4. Chứng minh kênh NPU Hexagon và Audio DSP đang mở:
```bash
ls -la /dev/*dsp*
```
- **Kết quả in ra:** Xuất hiện các driver:
  - `/dev/rdbg_cdsp` *(Compute DSP — Hexagon NPU v73 phục vụ suy luận AI)*
  - `/dev/adsprpc-smd` *(Audio DSP aDSP phục vụ tiền xử lý âm thanh)*
- **Ý nghĩa:** Xác thực phần cứng tăng tốc AI chuyên dụng sẵn sàng hoạt động.

### 5. Kiểm tra tệp mô hình PhoWhisper AI đã có sẵn trên bo mạch:
```bash
ls -lh /data/local/tmp/duovoice
```
- **Kết quả in ra:**
  ```text
  total 337M
  -rw-rw-rw- 1 root root 336M ... phowhisper_small_encoder_fp32.onnx
  ```
- **Ý nghĩa:** Chứng minh mô hình ASR nặng 336MB đã được triển khai trực tiếp vào bộ nhớ của chip Snapdragon.

---

## BƯỚC 3: THOÁT KHỎI THIẾT BỊ (QUAY LẠI WINDOWS)

Khi đã kiểm chứng xong, gõ:
```bash
exit
```
👉 **Dấu hiệu thành công:** Con trỏ quay trở lại môi trường Windows:
```powershell
PS D:\IBINU\Contest\OneVoice\DuoVoice>
```

---

## ⚡ MẸO NHANH: CHẠY KIỂM CHỨNG 1-CHẠM TỪ WINDOWS (KHÔNG CẦN VÀO SHELL)

Nếu bạn muốn chạy lướt toàn bộ 5 lệnh trên cùng 1 lúc để lấy kết quả nhanh cho video hoặc báo cáo:

```powershell
.\adb.exe shell "echo '[1] SoC:' && getprop ro.soc.model && echo '[2] Platform:' && getprop ro.board.platform && echo '[3] Machine:' && cat /sys/devices/soc0/machine && echo '[4] DSP Nodes:' && ls -la /dev/*dsp* && echo '[5] Model File:' && ls -lh /data/local/tmp/duovoice"
```
