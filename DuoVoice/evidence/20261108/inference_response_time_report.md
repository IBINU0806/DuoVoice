# Inference / response time

Suite: `evidence_20261108_135432`; observed interval: 2026-11-08T14:02:32.780497+07:00 to 2026-11-08T15:04:50.465268+07:00.

Segments: 392 steady-state utterance segments; primary available software metric: `speech_end_to_playback_ms` mean 4758.82, median 4508.32, P95 6320.32 ms (nearest-rank; n=381 segments).

Playback driver estimates are not acoustic onset measurements. The report makes no human or real-microphone claim.

## English template snippet

> On Intel64 Family 6 Model 170 Stepping 4, GenuineIntel / Windows-11-10.0.26300-SP0, build 00258c70c64e39507c3abe8166caea6679942594 (pipeline source hash b2d69c301fc026c6a481a9259c7dad417e78bf9ed783927dad61c280ad19988f), mode auto, real-time pacing: yes, physical playback requested: yes, translation was measured in 1 recorded session(s) from 2026-11-08T14:02:32.780497+07:00 to 2026-11-08T15:04:50.465268+07:00. The logs contain 364 planned input attempts, including 4 warm-up attempts; 360 steady-state input attempts were planned. They record 353 attempts with status ok, 11 errors, and 0 successful inputs with no utterance segment record. Across 392 steady-state utterance segments, `speech_end_to_playback_ms` was mean 4758.82 ms, median 4508.32 ms, and P95 6320.32 ms (nearest-rank; n=381 segments). This interval is last VAD speech frame to the driver-estimated onset of the first translated audio chunk; includes endpoint and queue waiting. It is a software or driver timing measure, not acoustic onset latency. Startup-to-ready values were 46661.8 ms by session and are excluded from steady-state statistics. Missing timing values: 0; failed segment records: 11.

## Steady-state timing by direction

Each cell is computed independently in milliseconds; component values are not added to estimate response time.

| Direction / pool | Metric | Mean ms | Median ms | P95 ms | n segments |
|---|---|---:|---:|---:|---:|
| pooled steady-state | ASR | 2913.96 | 2813.32 | 3778.3 | 381 |
| pooled steady-state | NMT | 759.646 | 665.407 | 1205.02 | 381 |
| pooled steady-state | TTS compute | 195.501 | 159.565 | 310.42 | 381 |
| pooled steady-state | speech_end_to_playback_ms | 4758.82 | 4508.32 | 6320.32 | 381 |
| vi-zh steady-state | ASR | 3217.19 | 3041.59 | 3916.73 | 183 |
| vi-zh steady-state | NMT | 805.994 | 702.475 | 1171.12 | 183 |
| vi-zh steady-state | TTS compute | 228.685 | 178.489 | 332.434 | 183 |
| vi-zh steady-state | speech_end_to_playback_ms | 5110.97 | 4758.32 | 6461.32 | 183 |
| zh-vi steady-state | ASR | 2633.71 | 2545.44 | 3273.51 | 198 |
| zh-vi steady-state | NMT | 716.808 | 645.476 | 1243.9 | 198 |
| zh-vi steady-state | TTS compute | 164.831 | 141.954 | 304.675 | 198 |
| zh-vi steady-state | speech_end_to_playback_ms | 4433.34 | 4149.32 | 5992.32 | 198 |

## Giải thích tiếng Việt

Báo cáo tổng hợp log theo từng segment utterance; đơn vị mẫu số của các metric là segment, còn phần coverage dùng input attempt. Có nhóm pooled, theo phiên, theo chiều dịch và nhóm kết hợp phiên/chiều; các nhóm steady-state loại warm-up. P95 dùng nearest-rank và được tính lại từ quan sát gốc. Giá trị âm, null, thiếu hoặc không hữu hạn được tính là thiếu, không dùng làm timing hợp lệ. Báo cáo cũng đếm input thành công nhưng không có segment. Mốc playback từ driver không chứng minh acoustic onset; không suy ra kết quả mic thật hoặc người nói thật.

## Input coverage

| Session | Planned total | Warm-up | Planned steady-state | Input result rows | Status ok | Errors | Cancelled | Successful inputs without segments |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| session_01 | 364 | 4 | 360 | 364 | 353 | 11 | 0 | 0 |

## Session metadata

| Session | Start | End | Startup to ready (ms) |
|---|---|---|---:|
| session_01 | 2026-11-08T14:02:32.780497+07:00 | 2026-11-08T15:04:50.465268+07:00 | 46661.834 |

## Backend, cache, and mode classes

- backend: {'asr': 'faster-whisper', 'nmt': 'nllb_pytorch', 'tts': 'piper_zh_offline'} (185 segments), {'asr': 'transformers', 'nmt': 'nllb_pytorch', 'tts': 'piper_vi_offline'} (200 segments), {'asr': None, 'nmt': None, 'tts': None} (11 segments)
- cache: disabled (385 segments), unknown (11 segments)
- mode: auto (396 segments)

Evidence index: `evidence_index.csv`; event sequence/timestamps are populated only when matching records exist in `events.jsonl`. Raw timing records remain the source for recalculation.
