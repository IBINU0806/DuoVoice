# Kế hoạch nâng cấp hội thoại Việt–Trung — 05/11/2026

Phạm vi đợt kiểm tra: source `DuoVoice/`. Các kết quả dưới đây được ghi trước
đợt đồng bộ bản nộp/publish. Không chỉnh model, reference dataset hoặc bằng chứng
benchmark cũ.

## Vấn đề và hướng thực hiện

1. **Tự nhận ngôn ngữ theo lượt nói.** Hiện mic bị gắn với một chiều cố định.
   Dùng Whisper multilingual đã có để nhận Việt/Trung, sau đó định tuyến sang
   PhoWhisper/Whisper, NLLB và giọng đọc đối ứng. Chụp chế độ cùng utterance để
   đổi lựa chọn không làm sai câu đang chờ. Giữ chiều chỉ định cho replay/dataset.
   Ngôn ngữ ngoài phạm vi hoặc chưa đủ tin cậy phải báo để nói lại.
2. **Nhận giọng trực tiếp.** Rà adaptive VAD, ngưỡng năng lượng, câu ngắn và
   buffer; chỉ thay hành vi khi có ca kiểm thử tái hiện vấn đề. Không tuyên bố
   tăng WER/CER nếu chưa đo corpus mới.
3. **TTS.** Rà cách chia cụm và mức tín hiệu tới playback, giữ cache/offline,
   hủy phản hồi và phát từng cụm. Không tải voice mới hay thêm dependency.
4. **Giao diện.** Mở vào tab hội thoại, hiển thị chế độ tự động và chiều thực tế,
   câu vừa nhận/bản dịch chữ lớn, chuyển bộ câu thử sang tab riêng. Giữ chọn
   mic/loa, phát lại, sao chép và xuất log.
5. **Kiểm chứng.** Test hành vi thất bại trước khi sửa; chạy toàn bộ regression,
   kiểm tra Tk thực, replay model local cả hai chiều và đo riêng language ID
   nếu môi trường có đủ tài nguyên. Review độc lập trước bàn giao.

## Giới hạn cần kiểm chứng thực tế

Đây là hội thoại luân phiên sau khi ngắt câu, không phải dịch đồng thời từng từ.
Cần thử mic/loa thật với hai người, tiếng ồn và echo để đánh giá chất lượng nghe;
test tự động và WAV replay không thay phép thử đó. Không bật barge-in mặc định.

## Kết quả

Đã triển khai cả bốn phần trên. Chi tiết thay đổi:

- Whisper multilingual phân loại bằng xác suất token ngôn ngữ, so với toàn bộ
  ngôn ngữ model hỗ trợ. Ngưỡng xác suất 0,45 và khoảng cách hai ứng viên 0,15 là
  ngưỡng bảo thủ ban đầu, chưa phải ngưỡng hiệu chuẩn trên giọng thật có nhiễu.
  Vietnamese tiếp tục dùng PhoWhisper; Chinese dùng Whisper. Tự nhận không đổi
  lựa chọn bộ câu mẫu. Câu thiếu tin cậy/ngoài phạm vi được báo để nói lại.
- Frame/utterance giữ chế độ lúc thu; câu đang xử lý không bị đổi chiều khi
  chỉnh GUI. Hủy trong bước phân loại bỏ qua lần ASR tiếp theo.
- Endpoint yêu cầu thêm năng lượng RMS ở nhánh tiếp tục lời nói bằng peak;
  click/nhiễu yếu không còn giữ câu mở tới 30 giây. Giữ phần đuôi lời nói nhỏ.
- TTS giảm peak theo tỷ lệ về headroom 0,95, giữ nguyên giọng nhỏ; giữ số thập
  phân, mã PLC.S7/TP.HCM, ngoặc kép và dấu câu ở biên giới hạn cụm. Không sinh
  cụm chỉ có dấu câu. Giữ cache/offline/cancellation.
- GUI mở vào hội thoại; preview hai dòng, toàn bộ nội dung nằm trong lịch sử
  cuộn. Tab câu thử riêng; thanh nút và thiết bị vừa cửa sổ tối thiểu 920×700,
  kể cả câu dài. Đóng stream mic ngay cả khi stop/start thất bại.

### Kiểm chứng

- Regression đầy đủ: **166 test, OK, 1 skip** (socket.sendmsg trên Windows),
  `pip check` không có dependency hỏng. Chạy bằng virtual environment dự án; có test Tk thật cho
  mặc định auto, đổi chế độ giữa lượt, nhãn ngôn ngữ, câu dài, geometry và
  cleanup thiết bị. Log:
  `.system_generated/conversation_venv_regression_verified_20261105.log`.
- LID model local: 8/8 WAV nhận đúng tiếng Việt/Trung; xác suất 0,9499–0,9996.
  Raw: `.system_generated/auto_language_2026_11_05.json`.
- Replay tích hợp cuối dùng virtual environment: **4 lượt auto xen kẽ + 2 lượt
  manual**, đúng hướng 6/6, ASR/NMT có nội dung và 6 WAV Piper hợp lệ, cache tắt,
  0 drop frame, 0 từ chối utterance, không lỗi pipeline. Raw JSON và WAV:
  `.system_generated/conversation_auto_e2e_venv_final_20261105.json` và thư mục
  cùng tên có hậu tố `_audio`. JSON có phiên bản package và SHA-256 source.
  Sau replay chỉ chỉnh thêm geometry/cleanup trong GUI; runtime ASR/NMT/TTS giữ
  cùng hash, các thay đổi GUI đã qua lượt regression 166 test sau cùng.
- Bốn lượt auto có trung bình LID **897,54 ms**; ASR gồm LID **2.565,45 ms**;
  NMT **837,10 ms**; TTS **193,67 ms**; cuối lời nói → waveform **4.055,00 ms**.
  Phạm vi rất nhỏ, không so với manual khác câu để khẳng định tăng tốc.
- Smoke Piper riêng: số mẫu vượt headroom ở hai câu Việt/Trung lần lượt giảm
  14→0 và 18→0; đây là kiểm tra dạng sóng, chưa phải điểm đánh giá nghe.
- Hai lượt review độc lập bắt được và đã đóng lỗi nhãn đang dịch, hủy sau LID,
  dấu câu ở biên cụm, preview câu dài và cleanup mic. Không tải model mới, thêm
  dependency hoặc gọi cloud TTS trong đợt kiểm tra.

Lệnh regression từ `DuoVoice/`:

```powershell
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe -m pip check
```

Máy kiểm tra thiếu Tcl trong Python 3.12, nên chỉ trong process kiểm tra Tk đã
trỏ `TCL_LIBRARY`/`TK_LIBRARY` tới Tcl 8.6 có sẵn của Python 3.14. Không đổi cài
đặt hệ thống. Trên máy thiếu Tk hoặc desktop, các ca GUI skip với lý do rõ.
Launcher riêng cho máy này ở `.system_generated/run_gui_local_20261105.bat`
áp dụng cùng hai biến môi trường rồi gọi launcher GUI chuẩn; không đưa vào Git.
Công cụ desktop không thấy cửa sổ preview nên chưa có QA bằng screenshot;
geometry/widget Tk đã được kiểm tra tự động.

Model vẫn có lỗi nội dung: ví dụ VM-0223 tiếng Việt có thể dịch thiếu “hộ chiếu”,
VM-0237 tiếng Việt có lặp từ. Không dùng smoke để tuyên bố tăng WER/CER hoặc chất
lượng ngữ nghĩa. Bước tiếp theo cần một bộ ghi mic Việt/Trung theo vùng giọng,
tiếng ồn và câu ngắn, đánh giá LID/WER/CER/dịch và nghe TTS trước khi đổi beam,
model hay ngưỡng. Giao tiếp hiện là từng lượt một ngôn ngữ; chưa kiểm chứng
chuyển ngôn ngữ giữa cùng một câu hoặc tiếng loa lọt ngược vào mic.
