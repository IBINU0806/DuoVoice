# Table 3 evidence draft

Actual context: campus. Read campus_context.json for device/software.

| Area | Result and method | Evidence reference |
|---|---|---|
| Translation quality | Pending bilingual review; 20 inputs, 0 failed; real examples in CSV/JSON | 01_translation_quality.json; quality_review.csv |
| Inference / response time | Last VAD speech frame to full waveform; mean 17787.584428571423 ms, median 16209.084, P95 29902.506; n=63 steady segments. Component timing is separate. | 02_inference_response_time.json; session_*/utterance_timings.jsonl |
| Model size | Model resources 3831957230 bytes; weights/config/installation separated in inventory. | 03_model_size.json; sizes/file_sizes.jsonl |
| Peak memory | Sampled process-tree RSS 6652149760 bytes; VRAM None (null means unavailable/not measured). | 04_peak_memory.json; measurements/session_*/measurement.json |
| Device operation & UX | partial_verification; observed duration 427.907908803958 s. Controls/interruption/recovery retained. | 05_device_operation_ux.json; ux_live |

Pending: quality_review, live_demo, video, benchmark_sessions

Five JSON reports are a team convention covering the template rows. Sample subset and repeat count must be reported; they do not represent the hidden test set. Video must be actual, continuous, show network disconnection immediately before live voice-to-voice, and cover the prepared scenario of about 30 minutes.
Piper/ASR native DSP component benchmarks are separate from whole-pipeline response time. Never relabel CPU host data as a QCS8550/NPU result.
