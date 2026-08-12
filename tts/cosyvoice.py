"""
CosyVoice TTS → Edge-TTS fallback (lightweight Chinese speech synthesis for PC demo)

IMPORTANT: Per the System Design doc (Stage 5), the production target is
CosyVoice2-0.5B (INT8) — an on-device, offline TTS engine with MOS 5.53.
This PC demo uses Microsoft Edge-TTS (zh-CN-XiaoxiaoNeural) as a practical
stand-in because:

  1. CosyVoice2 requires ~120MB of GPU VRAM and specific model weights not
     available in this demo checkout.
  2. Edge-TTS provides natural Chinese speech without model downloads.
  3. The API surface (StreamingTTS wrapper) is a drop-in compatible
     design — swap the CosyVoiceTTS inner implementation when migrating
     to edge hardware.

For edge deployment: replace this module with real CosyVoice2 ONNX inference.
"""
import asyncio
import io
import tempfile
import subprocess
import time
import numpy as np
from pathlib import Path
from typing import Optional


class CosyVoiceTTS:
    """TTS engine using Microsoft Edge-TTS (zh-CN voice)."""

    def __init__(self, session=None, model_path=None):
        self._voice = "zh-CN-XiaoxiaoNeural"  # natural female Mandarin voice
        self._rate = "+0%"                      # normal speed
        self._loaded = True

        # ── Init-time check: is edge_tts available? ──
        try:
            import edge_tts
            self._edge_tts_ok = True
        except ImportError:
            self._edge_tts_ok = False
            print("[TTS] ⚠ edge-tts not installed. Run: pip install edge-tts")
            print("[TTS]    Chinese TTS will be unavailable until installed.")

    def synthesize(self, text: str, lang: str = "zh", speaker_id: int = 0) -> Optional[np.ndarray]:
        """Synthesize Chinese text to PCM float32 waveform at 24kHz."""
        if not text or not text.strip():
            return None

        if not self._edge_tts_ok:
            print("[TTS] ⚠ edge-tts not available — generating fallback tone.")
            return self._fallback_beep(text)

        try:
            t0 = time.time()
            print(f"[TTS] Synthesizing: {text[:60]}{'…' if len(text) > 60 else ''}")
            audio_bytes = asyncio.run(self._synthesize_async(text))
            if audio_bytes is None:
                print("[TTS] Synthesis returned no data.")
                return None

            # Read WAV/MP3 bytes → numpy using soundfile
            import soundfile as sf
            audio, sr = sf.read(io.BytesIO(audio_bytes), dtype="float32")
            if audio.ndim > 1:
                audio = audio.mean(axis=1)
            result = audio.astype(np.float32)
            dur = len(result) / sr
            print(f"[TTS] ✓ Synthesized {dur:.1f}s audio ({len(result)} samples @ {sr}Hz) in {(time.time()-t0)*1000:.0f}ms")
            return result

        except Exception as e:
            print(f"[TTS] Synthesis error: {e}")
            import traceback
            traceback.print_exc()
            return self._fallback_beep(text)

    async def _synthesize_async(self, text: str) -> Optional[bytes]:
        """Async Edge-TTS call; returns WAV bytes."""
        try:
            import edge_tts

            communicate = edge_tts.Communicate(text, self._voice, rate=self._rate)
            chunks = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    chunks.append(chunk["data"])

            if not chunks:
                return None

            raw_mp3 = b"".join(chunks)

            # Convert MP3 → WAV via ffmpeg or direct decode
            try:
                return self._mp3_to_wav(raw_mp3)
            except Exception:
                # If ffmpeg unavailable, try returning MP3 directly (soundfile may handle it)
                return raw_mp3

        except ImportError:
            print("[TTS] edge-tts not installed. Run: pip install edge-tts")
            return None

    @staticmethod
    def _mp3_to_wav(mp3_data: bytes) -> bytes:
        """Convert MP3 bytes to WAV bytes using ffmpeg."""
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as mp3_f:
            mp3_f.write(mp3_data)
            mp3_path = mp3_f.name

        wav_path = mp3_path.replace(".mp3", ".wav")
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", mp3_path, "-f", "wav", "-ar", "24000", "-ac", "1", wav_path],
                capture_output=True, timeout=10, check=True,
            )
            with open(wav_path, "rb") as f:
                return f.read()
        finally:
            Path(mp3_path).unlink(missing_ok=True)
            Path(wav_path).unlink(missing_ok=True)

    def _fallback_beep(self, text: str) -> np.ndarray:
        """Generate a simple tone when TTS is unavailable."""
        sr = 24000
        duration = max(0.3, len(text) * 0.08)
        t = np.linspace(0, duration, int(sr * duration), endpoint=False)
        audio = 0.3 * np.sin(2.0 * np.pi * 440.0 * t)
        fade_len = min(int(sr * 0.02), len(audio) // 2)
        envelope = np.ones_like(audio)
        envelope[:fade_len] = np.linspace(0, 1, fade_len)
        envelope[-fade_len:] = np.linspace(1, 0, fade_len)
        return (audio * envelope).astype(np.float32)


class StreamingTTS:
    """Streaming wrapper for CosyVoiceTTS."""

    def __init__(self, session=None, model_path=None):
        self.tts = CosyVoiceTTS(session, model_path)

    def synthesize_stream(self, text: str) -> Optional[np.ndarray]:
        audio = self.tts.synthesize(text)
        if audio is None:
            return None
        return self._change_speed(audio, 1.15)

    @staticmethod
    def _change_speed(audio: np.ndarray, factor: float = 1.15) -> np.ndarray:
        if factor == 1.0 or len(audio) == 0:
            return audio
        indices = np.arange(0, len(audio), factor)
        indices = indices[indices < len(audio)]
        return np.interp(indices, np.arange(len(audio)), audio).astype(np.float32)
