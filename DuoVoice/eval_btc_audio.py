import sys
import os
import time
from pathlib import Path
import soundfile as sf
import numpy as np

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from asr.whisper import WhisperASR

print("=" * 80)
print("  EVALUATION: BTC AUDIO SAMPLES — SPEECH RECOGNITION (ASR)")
print("=" * 80)

man_dir = PROJECT_ROOT / "data" / "Vie-Man dataset"
vie_voice = man_dir / "Vie_voice"
man_voice = man_dir / "Man_voice"

test_ids = ["VM-0223", "VM-0244", "VM-0370"]

# 1. Test Vietnamese Audio with PhoWhisper (language="vi")
print("\n--- [1/2] Testing Vietnamese Audio Recognition (PhoWhisper, lang='vi') ---")
asr_vi = WhisperASR(model_id="vinai/PhoWhisper-small", language="vi")

for s_id in test_ids:
    wav_path = vie_voice / f"{s_id}.wav"
    txt_path = man_dir / "Vie_text" / f"{s_id}.txt"
    ref_text = txt_path.read_text(encoding="utf-8").strip() if txt_path.exists() else ""

    audio, sr = sf.read(str(wav_path))
    t0 = time.perf_counter()
    hyp_text = asr_vi.transcribe(audio, sample_rate=sr)
    lat_ms = (time.perf_counter() - t0) * 1000

    print(f"[{s_id}] Audio: {len(audio)/sr:.2f}s | Latency: {lat_ms:.0f}ms")
    print(f"  Reference VI:  {ref_text}")
    print(f"  Hypothesis VI: {hyp_text}")

# 2. Test Mandarin Audio (What happens if we pass Chinese audio to PhoWhisper vs Whisper-small?)
print("\n--- [2/2] Testing Mandarin Audio with PhoWhisper (lang='vi') ---")
for s_id in test_ids:
    wav_path = man_voice / f"{s_id}.wav"
    txt_path = man_dir / "Man_text" / f"{s_id}.txt"
    ref_text = txt_path.read_text(encoding="utf-8").strip() if txt_path.exists() else ""

    audio, sr = sf.read(str(wav_path))
    t0 = time.perf_counter()
    hyp_text = asr_vi.transcribe(audio, sample_rate=sr)
    lat_ms = (time.perf_counter() - t0) * 1000

    print(f"[{s_id}] Audio: {len(audio)/sr:.2f}s | Latency: {lat_ms:.0f}ms")
    print(f"  Reference ZH:  {ref_text}")
    print(f"  Hypothesis:    {hyp_text}")
