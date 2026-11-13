# Inference / response time

Suite: `evidence_20261112_155733`; observed interval: 2026-11-12T15:57:53.000540+07:00 to 2026-11-12T16:28:33.219471+07:00.

Segments: 65 steady-state utterance segments; primary available software metric: `speech_end_to_waveform_ms` mean 17787.6, median 16209.1, P95 29902.5 ms (nearest-rank; n=63 segments).

Playback driver estimates are not acoustic onset measurements. The report makes no human or real-microphone claim.

## English template snippet

> On aarch64 / Linux-5.15.170-qki-consolidate+-aarch64-with-glibc2.35, build b2d69c301fc026c6a481a9259c7dad417e78bf9ed783927dad61c280ad19988f, mode auto, real-time pacing: yes, physical playback requested: no, translation was measured in 3 recorded session(s) from 2026-11-12T15:57:53.000540+07:00 to 2026-11-12T16:28:33.219471+07:00. The logs contain 72 planned input attempts, including 12 warm-up attempts; 60 steady-state input attempts were planned. They record 69 attempts with status ok, 3 errors, and 0 successful inputs with no utterance segment record. Across 65 steady-state utterance segments, `speech_end_to_waveform_ms` was mean 17787.6 ms, median 16209.1 ms, and P95 29902.5 ms (nearest-rank; n=63 segments). This interval is last VAD speech frame to full translated waveform readiness; includes endpoint and queue waiting. It is a software or driver timing measure, not acoustic onset latency. Startup-to-ready values were 40341, 40266.4, 40653.5 ms by session and are excluded from steady-state statistics. Missing timing values: 0; failed segment records: 2.

## Steady-state timing by direction

Each cell is computed independently in milliseconds; component values are not added to estimate response time.

| Direction / pool | Metric | Mean ms | Median ms | P95 ms | n segments |
|---|---|---:|---:|---:|---:|
| pooled steady-state | ASR | 12026.5 | 11638.9 | 15414.4 | 63 |
| pooled steady-state | NMT | 4041.26 | 3661.28 | 6482.43 | 63 |
| pooled steady-state | TTS compute | 212.604 | 193.813 | 350.811 | 63 |
| pooled steady-state | speech_end_to_waveform_ms | 17787.6 | 16209.1 | 29902.5 | 63 |
| vi-zh steady-state | ASR | 12704 | 12133.8 | 18625.9 | 30 |
| vi-zh steady-state | NMT | 3752.29 | 3271.97 | 5852.73 | 30 |
| vi-zh steady-state | TTS compute | 221.791 | 208.053 | 405.584 | 30 |
| vi-zh steady-state | speech_end_to_waveform_ms | 17676.6 | 15915.3 | 31863.9 | 30 |
| zh-vi steady-state | ASR | 11410.6 | 10590.6 | 15005.2 | 33 |
| zh-vi steady-state | NMT | 4303.95 | 4097.33 | 7255.35 | 33 |
| zh-vi steady-state | TTS compute | 204.251 | 190.32 | 340.17 | 33 |
| zh-vi steady-state | speech_end_to_waveform_ms | 17888.5 | 16209.1 | 29902.5 | 33 |

## Giải thích tiếng Việt

Báo cáo tổng hợp log theo từng segment utterance; đơn vị mẫu số của các metric là segment, còn phần coverage dùng input attempt. Có nhóm pooled, theo phiên, theo chiều dịch và nhóm kết hợp phiên/chiều; các nhóm steady-state loại warm-up. P95 dùng nearest-rank và được tính lại từ quan sát gốc. Giá trị âm, null, thiếu hoặc không hữu hạn được tính là thiếu, không dùng làm timing hợp lệ. Báo cáo cũng đếm input thành công nhưng không có segment. Mốc playback từ driver không chứng minh acoustic onset; không suy ra kết quả mic thật hoặc người nói thật.

## Input coverage

| Session | Planned total | Warm-up | Planned steady-state | Input result rows | Status ok | Errors | Cancelled | Successful inputs without segments |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| session_01 | 24 | 4 | 20 | 24 | 24 | 0 | 0 | 0 |
| session_02 | 24 | 4 | 20 | 24 | 23 | 1 | 0 | 0 |
| session_03 | 24 | 4 | 20 | 24 | 22 | 2 | 0 | 0 |

## Session metadata

| Session | Start | End | Startup to ready (ms) |
|---|---|---|---:|
| session_01 | 2026-11-12T15:57:53.000540+07:00 | 2026-11-12T16:06:30.978010+07:00 | 40341.033 |
| session_02 | 2026-11-12T16:06:37.482373+07:00 | 2026-11-12T16:15:11.475084+07:00 | 40266.403 |
| session_03 | 2026-11-12T16:19:28.074711+07:00 | 2026-11-12T16:28:33.219471+07:00 | 40653.516 |

## Backend, cache, and mode classes

- backend: {'asr': 'faster-whisper', 'nmt': 'nllb_pytorch', 'tts': 'piper_zh_offline'} (36 segments), {'asr': 'transformers', 'nmt': 'nllb_pytorch', 'tts': 'piper_vi_offline'} (39 segments), {'asr': None, 'nmt': None, 'tts': None} (3 segments)
- cache: disabled (75 segments), unknown (3 segments)
- mode: auto (78 segments)

Evidence index: `evidence_index.csv`; event sequence/timestamps are populated only when matching records exist in `events.jsonl`. Raw timing records remain the source for recalculation.
