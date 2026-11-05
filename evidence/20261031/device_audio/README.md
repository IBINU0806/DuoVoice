# AI Hub held-out device audio

These are raw float WAV derivatives of held-out output tensors downloaded from the listed inference jobs. Every WAV uses IEEE float32 samples at the source Piper voice config sample rate. Samples were flattened only; no scaling, clipping, thresholding, trimming, or fallback synthesis was applied. `index.json` records tensor/NPZ hashes, job IDs, evaluation IDs, sample counts, ranges, and exact float WAV round-trip checks.

`20261031_rerun_piper_vi_cpu` and `20261031_rerun_piper_zh_cpu` cover the full Piper neural phoneme-to-waveform path. `20261031_rerun_vocoder_vi_fp32` and `20261031_rerun_vocoder_vi_int8` cover the trained vocoder segment only; these are not full TTS utterances. The FP32 vocoder run failed numerical parity and is explicitly marked `failed_parity`; its raw output is retained as failure evidence, not a passing result. Audio files are not subjective listening/quality scores.
