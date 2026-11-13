# Device operation & UX

Timestamped live microphone scenario, hashed raw output records and explicit operator observations; driver onset is not acoustic hearing.

Scenario: Live Vietnamese-Chinese factory dialogue
Build: see source hashes/runtime.json
Status: partial_verification; completed: False
Actual dialogue duration (s): 427.907908803958

## Microphone records

Driver playback is a software estimate, not acoustic onset.

| Record | Pair | Transcript | Translation | ASR ms | NMT ms | TTS ms | Waveform ms | Driver playback ms | TTS backend |
|---|---|---|---|---:|---:|---:|---:|---:|---|

Live microphone observations; see raw per-record backend/cache fields. Replay results are separate.

Operator confirmations: {"heard_pairs": [], "finished": false}
Application lifecycle (not dialogue duration): {"elapsed_s": 464.32515763503034, "active_dialogue_s": 427.90678603498964, "paused_microphone_s": 0.0}
Evidence: {"microphone_records_file": "microphone_records.json", "microphone_records_sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570", "trace_file": "events.jsonl", "network_file": "network_observation.json"}

## Events

- 2026-11-12T16:30:19.732348+07:00 note: pipeline initializing: vi ASR model
- 2026-11-12T16:30:32.497400+07:00 note: pipeline initializing: zh ASR model
- 2026-11-12T16:30:46.635121+07:00 note: pipeline initializing: NLLB translation model
- 2026-11-12T16:30:53.711500+07:00 note: pipeline initializing: vi TTS voice
- 2026-11-12T16:30:54.778468+07:00 note: pipeline initializing: zh TTS voice
- 2026-11-12T16:30:55.651470+07:00 note: pipeline ready
- 2026-11-12T16:30:55.793386+07:00 scenario_start: Microphone stream active; two people begin the prepared factory dialogue
- 2026-11-12T16:38:03.649478+07:00 control: stop; 
- 2026-11-12T16:38:03.701297+07:00 scenario_end: Operator dialogue stopped; duration excludes startup
