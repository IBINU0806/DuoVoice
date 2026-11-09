# Device Operation & UX: Live Microphone Dialogue Session

**Phương pháp:** Tổng hợp hồi cứu từ log benchmark_gui_1794137599.json kết hợp nhật ký chẩn đoán GUI; không phải ghi trực tiếp bằng monotonic clock.

- **Trạng thái:** Hoàn tất xử lý 7 lượt microphone; xác minh UX còn một phần, chưa xác nhận trải nghiệm nghe và thao tác phục hồi (attempted: True, completed: False)
- **Kịch bản:** DuoVoice PC offline: Real operator live microphone dialogue (7 utterances: 4 vi-zh, 3 zh-vi)
- **Bản dựng (Build):** HEAD 00258c70c64e39507c3abe8166caea6679942594
- **Thời lượng hội thoại thực tế (`actual_duration_s`):** `null` (không có mốc bấm giờ riêng cho hội thoại; không dùng khoảng GUI mở làm thời lượng).
- **Vòng đời ứng dụng GUI (`application_lifecycle`):** Mở lúc 18:28:51, đóng lúc 18:37:19 (507,7s uptime theo chẩn đoán).
- **File bằng chứng gốc:** `benchmark_gui_1794137599.json` (7.429 byte, SHA-256 `fd0547650f172811146d8fda2d974d15f1bf90e793929488422be710f56fca9d`).

## Chi tiết 7 lượt microphone theo thứ tự `record_index`

1. **[Lượt 1 - vi-zh]** `xin chào rất vui được gặp bạn.` → `您好,很高兴见到您.`
   - ASR: 2.528,1 ms | NMT: 710,8 ms | TTS: 128,0 ms (mixed) | Waveform: 4.266,0 ms | Driver playback: 4.376,6 ms | playback_started: True
2. **[Lượt 2 - vi-zh]** `tôi sẽ đến gặp bạn vào ngày mai.` → `我会见你明天.`
   - ASR: 2.423,5 ms | NMT: 504,1 ms | TTS: 133,1 ms (piper_zh_offline) | Waveform: 3.515,0 ms | Driver playback: 3.626,8 ms | playback_started: True
3. **[Lượt 3 - vi-zh]** `tôi đã làm quản lý ở can dược năm năm.` → `我在药房管理了五年.`
   - ASR: 2.494,6 ms | NMT: 632,4 ms | TTS: 144,8 ms (piper_zh_offline) | Waveform: 3.719,0 ms | Driver playback: 3.829,8 ms | playback_started: True
4. **[Lượt 4 - zh-vi]** `我很高興見到你` → `Tôi rất vui khi gặp anh.`
   - ASR: 1.809,4 ms | NMT: 485,5 ms | **TTS: 24,3 ms (wav_cache - TTS CACHE HIT)** | Waveform: 2.766,0 ms | Driver playback: 2.872,4 ms | playback_started: True
5. **[Lượt 5 - vi-zh]** `uống ba bà gai công sử.` → `喝了三种历史性草.`
   - ASR: 2.385,1 ms | NMT: 611,3 ms | TTS: 136,5 ms (piper_zh_offline) | Waveform: 3.578,0 ms | Driver playback: 3.688,5 ms | playback_started: True
6. **[Lượt 6 - zh-vi]** `我父親在這家公司工作` → `Cha tôi làm việc trong công ty này.`
   - ASR: 1.950,6 ms | NMT: 595,6 ms | TTS: 124,3 ms (piper_vi_offline) | Waveform: 3.125,0 ms | Driver playback: 3.235,9 ms | playback_started: True
7. **[Lượt 7 - zh-vi]** `我媽媽正在廚房做飯` → `Mẹ tôi đang nấu ăn trong phòng.` *(Bản dịch chưa hoàn hảo: 廚房 dịch thành "phòng", bảo toàn nguyên gốc)*
   - ASR: 1.964,4 ms | NMT: 576,6 ms | TTS: 106,2 ms (piper_vi_offline) | Waveform: 3.094,0 ms | Driver playback: 3.204,4 ms | playback_started: True

## Xác nhận hồi cứu & Phạm vi đánh giá

- **Xử lý pipeline:** 7/7 lượt microphone hoàn tất xử lý thành công, có âm thanh đầu ra và callback driver `playback_started: True`.
- **Cảm nhận nghe loa thực tế:** Ghi nhận `unknown` (chưa có phản hồi xác nhận nghe rõ từ người vận hành).
- **Thao tác ngắt / dừng / phục hồi:** Ghi nhận `unknown`.
- **Gián đoạn:** Không có lỗi tiến trình nào được ghi lại; thao tác phục hồi ghi nhận `unknown`.
- **Kết luận phạm vi:** Hoàn tất xử lý 7 lượt microphone; xác minh UX còn một phần, chưa đủ căn cứ xác nhận toàn bộ trải nghiệm nghe và thao tác phục hồi.
