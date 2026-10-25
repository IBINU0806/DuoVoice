import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import io
import time
import hashlib
import asyncio
from pathlib import Path
import numpy as np
import soundfile as sf
import edge_tts

PROJECT_ROOT = Path(__file__).resolve().parent
TTS_CACHE_DIR = PROJECT_ROOT / "cache" / "tts_cache"
TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)

def synthesize_speech(text: str, lang: str = "zh") -> np.ndarray:
    """Synthesize clean, natural human voice using Edge-TTS with persistent caching."""
    if not text or not text.strip():
        return np.zeros(0, dtype=np.float32)

    clean_text = text.strip()
    cache_key = hashlib.md5(f"{lang}:{clean_text}".encode("utf-8")).hexdigest()
    cache_file = TTS_CACHE_DIR / f"{cache_key}.wav"

    # Fast-path: Check cache
    if cache_file.exists():
        data, sr = sf.read(str(cache_file), dtype="float32")
        print(f"[TTS Cache HIT] {clean_text[:30]}... ({len(data)/sr:.2f}s, loaded in 0ms)")
        return data

    # Neural synthesis
    voice = "zh-CN-XiaoxiaoNeural" if lang in ("zh", "man") else "vi-VN-HoaiMyNeural"
    
    async def _async_synth():
        comm = edge_tts.Communicate(clean_text, voice)
        buf = io.BytesIO()
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                buf.write(chunk["data"])
        buf.seek(0)
        data, sr = sf.read(buf, dtype="float32")
        if data.ndim > 1:
            data = data.mean(axis=1)
        # Resample to 24000Hz if needed
        if sr != 24000:
            ratio = 24000 / sr
            new_len = int(len(data) * ratio)
            indices = np.linspace(0, len(data) - 1, new_len)
            data = np.interp(indices, np.arange(len(data)), data).astype(np.float32)
            sr = 24000
        # Save to cache
        sf.write(str(cache_file), data, 24000)
        return data

    t0 = time.perf_counter()
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        data = loop.run_until_complete(_async_synth())
        elapsed_ms = (time.perf_counter() - t0) * 1000
        print(f"[TTS Synthesized] '{clean_text}' ({voice}) -> {len(data)/24000:.2f}s in {elapsed_ms:.1f}ms")
        return data
    finally:
        loop.close()

# Test both languages
print("Testing Chinese synthesis:")
zh_audio = synthesize_speech("你带护照了吗？", lang="zh")
print("ZH audio max amplitude:", np.max(np.abs(zh_audio)))

print("\nTesting Vietnamese synthesis:")
vi_audio = synthesize_speech("Bạn đã mang hộ chiếu chưa?", lang="vi")
print("VI audio max amplitude:", np.max(np.abs(vi_audio)))
