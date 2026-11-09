# Device operation & UX

Retrospective summary from the original GUI microphone export and diagnostic log. Per-utterance timestamps and dialogue duration are unknown; not recorded with a monotonic clock.

Scenario: DuoVoice PC offline: Real operator live microphone dialogue (7 utterances: 4 vi-zh, 3 zh-vi)
Build: HEAD 00258c70c64e39507c3abe8166caea6679942594
Status: partial_verification; completed: False
Actual dialogue duration (s): None

## Microphone records

Driver playback is a software estimate, not acoustic onset.

| Record | Pair | Transcript | Translation | ASR ms | NMT ms | TTS ms | Waveform ms | Driver playback ms | TTS backend |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | vi-zh | xin chào rất vui được gặp bạn. | 您好,很高兴见到您. | 2528.136 | 710.824 | 128.045 | 4266.000 | 4321.317 | mixed |
| 2 | vi-zh | tôi sẽ đến gặp bạn vào ngày mai. | 我会见你明天. | 2423.469 | 504.143 | 133.113 | 3515.000 | 4133.317 | piper_zh_offline |
| 3 | vi-zh | tôi đã làm quản lý ở can dược năm năm. | 我在药房管理了五年. | 2494.629 | 632.444 | 144.795 | 3719.000 | 4305.317 | piper_zh_offline |
| 4 | zh-vi | 我很高興見到你 | Tôi rất vui khi gặp anh. | 1809.405 | 485.479 | 24.312 | 2766.000 | 3368.317 | wav_cache |
| 5 | vi-zh | uống ba bà gai công sử. | 喝了三种历史性草. | 2385.069 | 611.349 | 136.511 | 3578.000 | 4196.317 | piper_zh_offline |
| 6 | zh-vi | 我父親在這家公司工作 | Cha tôi làm việc trong công ty này. | 1950.642 | 595.569 | 124.316 | 3125.000 | 3742.317 | piper_vi_offline |
| 7 | zh-vi | 我媽媽正在廚房做飯 | Mẹ tôi đang nấu ăn trong phòng. | 1964.432 | 576.551 | 106.220 | 3094.000 | 3665.317 | piper_vi_offline |

Full TTS cache records: [4]; partial TTS cache records: [1]. Live microphone records are kept separate from corpus benchmark timing.

Operator confirmations: {"heard_speaker_both_directions": "unknown", "tested_interruption_stop_resume": "unknown", "observed_interruptions": "unknown", "session_dialogue_duration": "unknown"}
Application lifecycle (not dialogue duration): {"gui_process_log": "diagnostics/gui_1794137331454516000_79108.log", "gui_started_at_local": "2026-11-08T18:28:51.458514+07:00", "gui_closed_at_local": "2026-11-08T18:37:19.193996+07:00", "gui_uptime_s": 507.735, "note": "Khoảng thời gian mở và đóng tiến trình GUI; không dùng làm thời lượng đàm thoại (thời lượng đàm thoại thực tế không có mốc đo độc lập nên để null)."}
Evidence: {"raw_log_file": "benchmark_gui_1794137599.json", "raw_log_sha256": "fd0547650f172811146d8fda2d974d15f1bf90e793929488422be710f56fca9d", "raw_log_size_bytes": 7429, "gui_diagnostic_log": "diagnostics/gui_1794137331454516000_79108.log", "source_type": "recovered_from_recycle_bin_and_operator_gui_export"}

## Events

- timestamp unknown scenario_start: Bắt đầu phiên đàm thoại microphone thật qua GUI (thời lượng và mốc thời gian từng câu không có trong log raw; giờ mở/đóng GUI lưu tại application_lifecycle)
- timestamp unknown control: gui-init: nạp PhoWhisper-small CT2, Whisper-small HF, NLLB-200, Piper TTS vào RAM
- timestamp unknown control: start-conversation: người vận hành mở mic tiến hành hội thoại song ngữ
- timestamp unknown note: Lượt 1 [vi-zh]: transcript='xin chào rất vui được gặp bạn.' -> translation='您好,很高兴见到您.' | ASR=2528.1ms, NMT=710.8ms, TTS=128.0ms (mixed), Waveform=4266.0ms, PlaybackDriver=4321.3ms, playback_started=True
- timestamp unknown note: Lượt 2 [vi-zh]: transcript='tôi sẽ đến gặp bạn vào ngày mai.' -> translation='我会见你明天.' | ASR=2423.5ms, NMT=504.1ms, TTS=133.1ms (piper_zh_offline), Waveform=3515.0ms, PlaybackDriver=4133.3ms, playback_started=True
- timestamp unknown note: Lượt 3 [vi-zh]: transcript='tôi đã làm quản lý ở can dược năm năm.' -> translation='我在药房管理了五年.' | ASR=2494.6ms, NMT=632.4ms, TTS=144.8ms (piper_zh_offline), Waveform=3719.0ms, PlaybackDriver=4305.3ms, playback_started=True
- timestamp unknown note: Lượt 4 [zh-vi]: transcript='我很高興見到你' -> translation='Tôi rất vui khi gặp anh.' | ASR=1809.4ms, NMT=485.5ms, TTS=24.3ms (wav_cache), Waveform=2766.0ms, PlaybackDriver=3368.3ms, playback_started=True | Ghi chú: TTS_CACHE_HIT (tts_ms=24.31ms)
- timestamp unknown note: Lượt 5 [vi-zh]: transcript='uống ba bà gai công sử.' -> translation='喝了三种历史性草.' | ASR=2385.1ms, NMT=611.3ms, TTS=136.5ms (piper_zh_offline), Waveform=3578.0ms, PlaybackDriver=4196.3ms, playback_started=True
- timestamp unknown note: Lượt 6 [zh-vi]: transcript='我父親在這家公司工作' -> translation='Cha tôi làm việc trong công ty này.' | ASR=1950.6ms, NMT=595.6ms, TTS=124.3ms (piper_vi_offline), Waveform=3125.0ms, PlaybackDriver=3742.3ms, playback_started=True
- timestamp unknown note: Lượt 7 [zh-vi]: transcript='我媽媽正在廚房做飯' -> translation='Mẹ tôi đang nấu ăn trong phòng.' | ASR=1964.4ms, NMT=576.6ms, TTS=106.2ms (piper_vi_offline), Waveform=3094.0ms, PlaybackDriver=3665.3ms, playback_started=True | Ghi chú: IMPERFECT_TRANSLATION (廚房 -> 'phòng' thay vì 'nhà bếp')
- timestamp unknown control: export-benchmark-log: người vận hành nhấn nút 'Xuất Log Benchmark' lưu 7 bản ghi vào benchmark_gui_1794137599.json
- timestamp unknown note: retrospective-status: cảm nhận nghe loa hai chiều, thao tác ngắt/dừng/phục hồi ghi nhận unknown; không có sự cố crash tiến trình
- timestamp unknown scenario_end: Hoàn tất xử lý 7 lượt microphone; xác minh UX còn một phần, chưa xác nhận trải nghiệm nghe và thao tác phục hồi
