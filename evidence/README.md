# DuoVoice evidence

## PC, 13 November 2026

`20261113/pc_demo/benchmark_gui_1794549029.json` contains 104 exported microphone translation segments (51 VI-to-ZH, 53 ZH-to-VI). Mean VAD-end-to-complete-waveform latency is 8.556 seconds; P95 is 12.162 seconds. Playback-driver timing is a software estimate, not an acoustic measurement. Five records contain cached TTS chunks. Exported records do not establish all attempted inputs succeeded or translation accuracy.

`VIDEO_REFERENCE.json` identifies the separately supplied 33:04.81 PC video by URL and SHA-256. `OPERATOR_CONFIRMATION.json` records the user's confirmation that the 9 November model/configuration match the 13 November demonstration. Historical review files are retained unchanged; they predate that confirmation. The 14 November video review confirms Windows Quick Settings shows Wi-Fi switched off at approximately 00:06, before application launch. The conversation-mode window is approximately 31:46.8 within the 33:04.81 recording, including pauses, inference and playback. Continuous monitoring of all network interfaces was not recorded. See `20261113/pc_demo/VIDEO_REVIEW_20261114.json`; earlier review files remain historical.

## AIBox, 12 November 2026

`20261112/AIBox_reviewed/results/evidence_20261112_155733/` contains the five JSON reports, TABLE_3.md, sessions, errors, output waveforms, network observations and raw resource measurements. Three sessions completed with 24/24, 23/24 and 22/24 successful input executions, including warm-up. This execution count is not translation accuracy. Twenty quality samples remain unreviewed.

The reviewed bundle preserves original raw data and the audit trail for a nested checksum correction. The outer `BUNDLE_CHECKSUMS.sha256` and inner manifests remain unchanged. Separate DSP profiles do not establish end-to-end NPU execution; the ASR component failed its numerical parity screen.

`20261112/collection_source/` archives acquisition scripts and relevant tests from the original full laptop/AIBox workspace. Its launchers retain their original workspace paths. They are supplementary source records, not installed PC entry points. The PC entry point is run_offline.bat at the package root. ARM64 dependencies and SDK are not part of the Windows PC wheelhouse.

## Historical measurements

`20261108/` and `packaging_validation_20261109/` retain the earlier evidence and its limitations. Do not describe those logs as the newer PC or AIBox sessions.

## Prototype document and package validation

[`C.T.L.B.T_Prototype Submission_V3.docx`](../docs/C.T.L.B.T_Prototype%20Submission_V3.docx) is the completed current document. `docs/Prototype_Submission_WORKING_20261113.docx` is retained as a historical snapshot. Original release validation logs remain under `packaging_validation_finish_v1/`; the 14 November review is reported in [`docs/TEST_REPORT_2026_11_14.md`](../docs/TEST_REPORT_2026_11_14.md). No inference benchmark was rerun during source synchronization.

## OVAC Eval Mode Self-Test, 26 November 2026

`eval_20261126/` preserves the text-only self-test records (`README_EVAL.md`, `checksums.txt`, `manifest.csv`, `selftest_output/{STARTED,DONE,log.txt,result.csv}`, and verification receipts) for the 360-utterance offline CLI self-test (`360/360 ok`, `elapsed_s=1561.27`, `duration_ms=1431690`). The full `2.918 GB` CLI ZIP (`DuoVoice_CTLBT_Eval_Windows_x64.zip`) and the `360` output WAV files are distributed via the submission Google Drive folder under `NOP_EVAL_ONEVOICE_20261126/`. Package validation logs for this update are recorded under `packaging_validation_20261126/` and [`docs/TEST_REPORT_2026_11_26.md`](../docs/TEST_REPORT_2026_11_26.md).
