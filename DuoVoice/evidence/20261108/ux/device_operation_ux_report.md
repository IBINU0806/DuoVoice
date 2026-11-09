# Device operation & UX

Operator observations timestamped at entry with monotonic clock; not automatic UI verification.

Scenario: DuoVoice PC offline: Real device & UX verification (Microphone / Speaker interaction)
Build: HEAD 00258c70c64e39507c3abe8166caea6679942594
Status: aborted
Actual duration (s): 42.85899999993853

- 2026-11-08T18:22:04.151234+07:00 scenario_start: 
- 2026-11-08T18:22:05.151613+07:00 note: OS: Windows-11-10.0.26300-SP0, CPU: Intel64 Family 6 Model 170 Stepping 4, RAM: 16 GB, backend: CPU offline
- 2026-11-08T18:22:06.152043+07:00 control: start-gui (launcher run_gui.bat)
- 2026-11-08T18:22:39.861145+07:00 note: app-ready-ms=33703.0; PhoWhisper-small CT2, Whisper-small HF, NLLB-200, Piper TTS loaded into memory
- 2026-11-08T18:22:41.409176+07:00 control: select-audio-devices: Input=1 (Microphone AB13X USB Audio), Output=4 (Speakers AB13X USB Audio)
- 2026-11-08T18:22:42.909866+07:00 control: test-speaker: sent test tone to Speakers AB13X USB Audio (device 4)
- 2026-11-08T18:22:44.911158+07:00 note: physical-interaction-stopped: Không có người vận hành tại phòng máy để nói trực tiếp vào microphone hoặc nghe xác nhận âm thanh phát từ loa; tuân thủ quy tắc không dùng text/replay thay thế mic thật
- 2026-11-08T18:22:47.006252+07:00 scenario_end: aborted Dừng tại bước kiểm thử âm học/lời nói vật lý: Cần người vận hành trực tiếp nói 3 câu mỗi thứ tiếng và nghe loa để hoàn tất xác minh; chưa xác minh đàm thoại mic thực
