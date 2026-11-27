# DuoVoice - Phase 3

**Dịch giọng nói Việt ⇄ Trung ngoại tuyến · Nhóm C.T.L.B.T · OneVoice**

DuoVoice nhận dạng giọng nói, dịch và đọc bản dịch ngay trên máy tính. Ứng dụng tự nhận diện tiếng Việt hoặc tiếng Trung theo từng lượt nói, hỗ trợ hội thoại hai chiều, chọn thiết bị âm thanh và xuất log đo hiệu năng.

Phiên bản PC sử dụng CPU trên Windows x64. Repository cung cấp source code, model, dataset Việt–Trung, bộ cài dependency offline và tài liệu Phase 3.

## Bắt đầu

### Yêu cầu

- Windows x64; cấu hình đã kiểm thử: Windows 11, Intel Core Ultra 7 155H, RAM 16 GB.
- CPython **3.12 x64** có **Tcl/Tk**, được cài sẵn và thêm vào PATH.
- Ít nhất **12 GB** dung lượng trống; microphone và loa hoặc tai nghe.
- Khi clone từ GitHub, tải đủ model và wheel bằng Git LFS trước khi sử dụng offline.

```powershell
git lfs install
git clone https://github.com/IBINU0806/OneVoice_DuoVoice_C.T.L.B.T_Submission.git
cd OneVoice_DuoVoice_C.T.L.B.T_Submission
git lfs pull
python --version
python -m tkinter
```

Đóng cửa sổ kiểm tra Tkinter, sau đó cài đặt và chạy:

```powershell
.\setup_offline.bat
.\verify_submission.bat
.\run_offline.bat
```

`setup_offline.bat` tạo môi trường `myenv`, cài 70 dependency từ wheelhouse theo lock SHA-256 và ghép model NLLB từ các phần vận chuyển. Những lần sử dụng tiếp theo chỉ cần chạy `run_offline.bat`. Tạo môi trường mới tại máy sử dụng; giữ nguyên vị trí thư mục sau khi cài.

Xem [hướng dẫn cài đặt](docs/INSTALL_OFFLINE_VI.md) để xử lý lỗi Python, Tkinter, model hoặc Git LFS.

## Sử dụng

1. Chọn **Mic** và **Loa**, nhấn **Test Loa** để kiểm tra âm thanh.
2. Chờ model tải xong, bật **Tự nhận Việt ⇄ Trung** và nhấn **BẮT ĐẦU HỘI THOẠI**.
3. Nói luân phiên, ngừng một nhịp sau mỗi lượt để ứng dụng dịch và phát âm thanh.
4. Dùng **NGẮT PHÁT** để hủy lời đọc hoặc **DỪNG HỘI THOẠI** để kết thúc.

Tab **Thử câu & dữ liệu** hỗ trợ câu mẫu và audio dataset. Dùng tai nghe khi tiếng loa lọt vào microphone.

Giao diện dòng lệnh:

```powershell
.\run_cli.bat --list-devices
.\run_cli.bat --pair auto
.\run_cli.bat --pair vi-zh
.\run_cli.bat --pair zh-vi
```

Chế độ chấm tự động OVAC (Bước 1 Giai đoạn 3, đọc thư mục WAV input và ghi WAV đầu ra theo `manifest.csv` ở chế độ offline):

```powershell
.\run_eval.bat "C:\OVAC\input" "C:\OVAC\output"
```

Tải ZIP CLI Windows x64 và kết quả tự kiểm thử từ [thư mục DuoVoice Eval Mode](https://drive.google.com/drive/folders/1t0t1pmDu4cSGglwddtvNajY2YVN3WLGL). Giải nén ZIP rồi chạy lệnh trên.

Xem chi tiết khai báo và bản tự kiểm thử `360/360` mẫu tại [README_EVAL.md](README_EVAL.md), [bằng chứng eval 26/11](evidence/eval_20261126/README.md) và [ghi chú 26/11](docs/RELEASE_2026_11_26.md).

## Kiến trúc

| Thành phần | Công nghệ | Vai trò |
| --- | --- | --- |
| Thu âm và tiền xử lý | SoundDevice, VAD, lọc âm thanh | Thu âm, xác định kết thúc lượt nói |
| Nhận dạng tiếng Việt | PhoWhisper, Faster-Whisper | Chuyển giọng nói thành văn bản |
| Nhận dạng tiếng Trung và ngôn ngữ | Whisper | Nhận dạng và chọn chiều dịch |
| Dịch máy | NLLB-200 distilled 600M | Dịch Việt ⇄ Trung |
| Tổng hợp giọng nói | Piper | Phát bản dịch bằng model local |
| Giao diện | Tkinter, CLI | Điều khiển hội thoại và xuất log |

Pipeline tách thu âm, suy luận và phát âm thanh thành các worker riêng. ASR xử lý sau khi kết thúc lượt nói; NMT dịch đoạn và TTS phát theo cụm. Các launcher PC bật chế độ offline và tắt TTS trực tuyến.

## Tài liệu và kết quả

- [Prototype Submission V3](docs/C.T.L.B.T_Prototype%20Submission_V3.docx): tài liệu hoàn thành của nhóm.
- [Thư mục tài liệu và video](https://drive.google.com/drive/folders/1FCYt78CEJ56uDNZszR_KCqrok6NdJKjG): các file được phân phối qua Drive.
- [Danh mục bằng chứng](evidence/README.md): log PC, AIBox, kết quả và nguồn đo.
- [Hướng dẫn đo và xuất báo cáo](docs/EVIDENCE_RUNBOOK_VI.md).
- [Thông tin build](docs/BUILD_INFO.json), [manifest gói](docs/PACKAGE_MANIFEST.json) và [manifest model](docs/MODEL_MANIFEST.json).

| Phiên đo | Kết quả chính | Phạm vi |
| --- | --- | --- |
| PC corpus · 08/11/2026 | 349/360 input steady-state thành công; 11 lỗi | Dữ liệu lịch sử; điểm chất lượng do AI đánh giá văn bản |
| AIBox · 12/11/2026 | 24/24, 23/24 và 22/24 input thành công qua ba phiên | Bao gồm warm-up; chạy CPU, profile DSP được báo cáo riêng |
| PC microphone · 13/11/2026 | 104 record; trung bình 8,556 giây; P95 12,162 giây | Từ kết thúc giọng nói đến waveform hoàn chỉnh; P95 nội suy tuyến tính |

Video PC dài **33:04,81**, thể hiện thao tác tắt Wi-Fi ở khoảng **00:06**; cửa sổ hội thoại hoạt động khoảng **31:46,8**, bao gồm thời gian nghỉ, xử lý và phát âm thanh. Video được cung cấp riêng trên Drive và có SHA-256 trong [tham chiếu video](evidence/20261113/pc_demo/VIDEO_REFERENCE.json).

Năm record PC có sử dụng TTS cache. Các log xuất ra không xác định tổng số lượt thử hoặc độ chính xác bản dịch. Chưa có phép đo âm học full-duplex, voice cloning hay bằng chứng chạy toàn bộ ứng dụng E2E trên NPU Snapdragon. Xem [phạm vi và giới hạn](docs/LIMITATIONS.md) để diễn giải số liệu.

## Kiểm tra

```powershell
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe test_new_tts.py
.\verify_submission.bat
```

`verify_submission.bat` kiểm tra hash payload, Git LFS pointer, cú pháp Python và dependency offline. `test_new_tts.py` chạy thử hai model giọng nói. Báo cáo lần rà soát hiện tại nằm trong [kết quả kiểm tra](docs/TEST_REPORT_2026_11_14.md).

| File dependency | Mục đích |
| --- | --- |
| `requirements-offline.lock.txt` | Cài đặt offline với phiên bản và SHA-256 đầy đủ |
| `requirements.txt` | Dependency runtime phục vụ phát triển |
| `requirements-qualcomm.txt` | Công cụ AI Hub tùy chọn; không cần cho ứng dụng PC |

Công cụ Qualcomm sử dụng `QUALCOMM_AI_HUB_API_TOKEN` hoặc cấu hình SDK cục bộ. Không lưu thông tin xác thực trong source code.

## Giấy phép và nguồn dữ liệu

Model, dataset và thư viện bên thứ ba có điều khoản sử dụng riêng. Xem [Third-party notices](docs/THIRD_PARTY_NOTICES.md) và các giấy phép kèm theo trong `docs/licenses/`.
