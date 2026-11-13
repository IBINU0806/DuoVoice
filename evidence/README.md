# Evidence index -- finish-v1

## PC, 13 November 2026

`20261113/pc_demo/benchmark_gui_1794549029.json` contains 104 exported microphone translation segments (51 VI-to-ZH, 53 ZH-to-VI). Mean VAD-end-to-complete-waveform latency is 8.556 seconds; P95 is 12.162 seconds. Playback-driver timing is a software estimate, not an acoustic measurement. Five records contain cached TTS chunks. Exported records do not establish all attempted inputs succeeded or translation accuracy.

`VIDEO_REFERENCE.json` identifies the separately supplied 33:04.81 PC video by URL and SHA-256. `OPERATOR_CONFIRMATION.json` records the user's confirmation that the 9 November model/configuration match the 13 November demonstration. Historical review files are retained unchanged; they predate that confirmation. No network-disconnection action has been verified by the sampled review.

## AIBox, 12 November 2026

`20261112/AIBox_reviewed/results/evidence_20261112_155733/` contains the five JSON reports, TABLE_3.md, sessions, errors, output waveforms, network observations and raw resource measurements. Three sessions completed with 24/24, 23/24 and 22/24 successful input executions, including warm-up. This execution count is not translation accuracy. Twenty quality samples remain unreviewed.

The reviewed bundle preserves original raw data and the audit trail for a nested checksum correction. The outer `BUNDLE_CHECKSUMS.sha256` and inner manifests remain unchanged. Separate DSP profiles do not establish end-to-end NPU execution; the ASR component failed its numerical parity screen.

`20261112/collection_source/` archives acquisition scripts and relevant tests from the original full laptop/AIBox workspace. Its launchers retain their original workspace paths. They are supplementary source records, not installed PC entry points. The PC entry point is run_offline.bat at the package root. ARM64 dependencies and SDK are not part of the Windows PC wheelhouse.

## Historical measurements

`20261108/` and `packaging_validation_20261109/` retain the earlier evidence and its limitations. Do not describe those logs as the newer PC or AIBox sessions.

## Working document and validation

`docs/Prototype_Submission_WORKING_20261113.docx` is an unchanged snapshot of the document being edited, not a final submission. Package validation logs are stored under `packaging_validation_finish_v1/`. No inference benchmark is rerun during packaging.
