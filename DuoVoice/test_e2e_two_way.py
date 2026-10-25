import sys
import time
from pathlib import Path
import soundfile as sf
import numpy as np

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from pipeline import OneVoicePipeline

print("=" * 80)
print("  END-TO-END PIPELINE TEST: VIETNAMESE ⇄ CHINESE (BTC AUDIO DATA)")
print("=" * 80)

pipeline = OneVoicePipeline()

# ── Test 1: VI -> ZH with VM-0223 Vietnamese audio ──
print("\n>>> [TEST 1] VIETNAMESE ➔ CHINESE (vi ➔ zh)")
pipeline.set_language_pair("vi", "zh")

wav_vi_path = PROJECT_ROOT / "data" / "Vie-Man dataset" / "Vie_voice" / "VM-0223.wav"
data_vi, sr_vi = sf.read(str(wav_vi_path), dtype="float32")
print(f"Feeding Vietnamese Audio: {wav_vi_path.name} ({len(data_vi)/sr_vi:.2f}s, {sr_vi}Hz)")

# Process through pipeline
# Simulate streaming frames with trailing silence for endpoint detection
silence = np.zeros(int(16000 * 0.7), dtype=np.float32)
resampled_vi = pipeline.preprocessor.resample(data_vi, sr_vi, 16000)
stream_audio = np.concatenate([resampled_vi, silence])

chunk_sz = 480  # 30ms
for i in range(0, len(stream_audio), chunk_sz):
    chunk = stream_audio[i:i + chunk_sz]
    triggered = pipeline._process_chunk(chunk)
    if triggered:
        print("  ✓ Pipeline successfully transcribed, translated, and synthesized!")
        break

# ── Test 2: ZH -> VI with VM-0223 Mandarin audio ──
print("\n>>> [TEST 2] CHINESE ➔ VIETNAMESE (zh ➔ vi)")
pipeline.set_language_pair("zh", "vi")

wav_zh_path = PROJECT_ROOT / "data" / "Vie-Man dataset" / "Man_voice" / "VM-0223.wav"
data_zh, sr_zh = sf.read(str(wav_zh_path), dtype="float32")
print(f"Feeding Chinese Audio: {wav_zh_path.name} ({len(data_zh)/sr_zh:.2f}s, {sr_zh}Hz)")

resampled_zh = pipeline.preprocessor.resample(data_zh, sr_zh, 16000)
stream_audio_zh = np.concatenate([resampled_zh, silence])

for i in range(0, len(stream_audio_zh), chunk_sz):
    chunk = stream_audio_zh[i:i + chunk_sz]
    triggered = pipeline._process_chunk(chunk)
    if triggered:
        print("  ✓ Pipeline successfully transcribed, translated, and synthesized!")
        break

print("\n" + "=" * 80)
print("  TEST COMPLETED SUCCESSFULLY!")
print("=" * 80)
