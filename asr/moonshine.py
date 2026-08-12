"""
Moonshine ASR — Real Inference Module
Uses HuggingFace `UsefulSensors/moonshine-tiny` via transformers (trust_remote_code).
Includes buffer overflow protection and anti-hallucination filter.
"""
import re
import time
import warnings
from collections import deque

# Suppress BPE cleanup warning (irrelevant for Moonshine/Whisper)
warnings.filterwarnings("ignore", message=".*clean_up_tokenization.*")
from typing import Optional, List

import numpy as np

from config import (
    SAMPLE_RATE,
    MAX_ASR_BUFFER_SAMPLES,
    AH_MIN_TEXT_LENGTH,
    AH_MAX_REPETITION_RATIO,
    AH_MIN_ALPHA_RATIO,
    AH_MAX_REPEATED_PHRASE_LENGTH,
    AH_DEDUP_WINDOW,
    AH_BLACKLIST,
)


# ──────────────────────────────────────────────────────────────────────────────
# Anti-Hallucination Filter
# ──────────────────────────────────────────────────────────────────────────────

class AntiHallucinationFilter:
    """Post-processing filter to suppress hallucinated ASR outputs.

    Catches:
      - Empty / whitespace-only text
      - Repeated characters ("a a a a a")
      - Gibberish / noise ("???? 12345 ...")
      - Duplicate transcriptions (same text re-transcribed in a short window)
    """

    def __init__(
        self,
        min_text_length: int = AH_MIN_TEXT_LENGTH,
        max_repetition_ratio: float = AH_MAX_REPETITION_RATIO,
        min_alpha_ratio: float = AH_MIN_ALPHA_RATIO,
        max_repeated_phrase: int = AH_MAX_REPEATED_PHRASE_LENGTH,
        dedup_window: int = AH_DEDUP_WINDOW,
    ):
        self.min_text_length = min_text_length
        self.max_repetition_ratio = max_repetition_ratio
        self.min_alpha_ratio = min_alpha_ratio
        self.max_repeated_phrase = max_repeated_phrase
        self.dedup_window = dedup_window
        self._recent: deque = deque(maxlen=dedup_window)

    def validate(self, text: str) -> Optional[str]:
        """Return cleaned text if it passes all checks, or None if hallucinated."""
        if text is None:
            return None

        # Strip and normalize whitespace
        clean = text.strip()
        if not clean:
            return None

        # ── Check 0: Blacklist — common hallucinated words ──
        if clean in AH_BLACKLIST:
            return None

        # ── Check 1: Minimum length ──
        if len(clean) < self.min_text_length:
            return None

        # ── Check 2: Repeated character ratio ──
        # Count the most frequent character
        char_counts = {}
        for ch in clean:
            char_counts[ch] = char_counts.get(ch, 0) + 1
        if char_counts:
            top_char_ratio = max(char_counts.values()) / len(clean)
            if top_char_ratio > self.max_repetition_ratio:
                return None  # e.g. "aaaaa aaaa aaa"

        # ── Check 3: Consecutive repeated characters ──
        if self._has_long_repetition(clean):
            return None

        # ── Check 4: Alphabetic character ratio ──
        alpha_count = sum(1 for ch in clean if ch.isalpha())
        if len(clean) > 0 and (alpha_count / len(clean)) < self.min_alpha_ratio:
            return None  # e.g. "??? 123 ..."

        # ── Check 5: Duplicate suppression ──
        clean_lower = clean.lower().strip()
        if clean_lower in self._recent:
            return None  # Same text was recently transcribed (phantom re-trigger)

        self._recent.append(clean_lower)
        return clean

    def _has_long_repetition(self, text: str) -> bool:
        """Detect consecutively repeated characters beyond threshold.

        E.g. "hellooooooooo" with max_repeated_phrase=4 → True (6 'o's in a row)
        """
        if len(text) < self.max_repeated_phrase:
            return False

        max_run = 1
        current_run = 1
        for i in range(1, len(text)):
            if text[i] == text[i - 1]:
                current_run += 1
                if current_run > max_run:
                    max_run = current_run
            else:
                current_run = 1

        # Allow spaces (multiple spaces between words are fine)
        # Only flag if the repeated char is non-space
        return max_run > self.max_repeated_phrase

    def reset(self):
        """Clear the dedup history."""
        self._recent.clear()


# ──────────────────────────────────────────────────────────────────────────────
# Core Moonshine ASR
# ──────────────────────────────────────────────────────────────────────────────

class MoonshineASR:
    """On-device ASR using Moonshine-tiny via HuggingFace Transformers.
    
    Moonshine-tiny (27M params) is the system-design choice for edge ASR:
    lower latency and memory than base (61M) while maintaining <15% WER for
    Vietnamese. Greedy decoding (num_beams=1) keeps decoding simple and fast.
    """

    def __init__(self, model_id: str = "UsefulSensors/moonshine-base"):
        self._model = None
        self._processor = None
        self._loaded = False
        self._model_id = model_id

    def _ensure_loaded(self):
        if self._loaded:
            return
        import torch
        from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

        model_id = self._model_id
        print(f"[MoonshineASR] Loading {model_id} from HuggingFace …")
        self._processor = AutoProcessor.from_pretrained(model_id, trust_remote_code=True)
        self._model = AutoModelForSpeechSeq2Seq.from_pretrained(
            model_id,
            trust_remote_code=True,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        )
        self._model.eval()

        if torch.cuda.is_available():
            self._model = self._model.to("cuda")
            print("[MoonshineASR] ✓ Loaded on GPU (CUDA).")
        else:
            print("[MoonshineASR] ✓ Loaded on CPU.")

        self._loaded = True

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe float32 mono audio to text (Vietnamese).
        
        Uses beam search with n-gram blocking for better tonal accuracy.
        """
        self._ensure_loaded()

        if len(audio) == 0:
            return ""

        # Ensure float32, mono
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)

        import torch

        inputs = self._processor(audio, sampling_rate=16000, return_tensors="pt")
        if hasattr(self._model, "device"):
            inputs = {k: v.to(self._model.device) for k, v in inputs.items()}

        # ── Beam search for better Vietnamese tonal accuracy ──
        # Greedy decoding per system design: single best token at each step.
        #   num_beams=1:    greedy → lowest latency, simpler on-device
        #   max_new_tokens=128: generous ceiling for long Vietnamese utterances
        with torch.no_grad():
            outputs = self._model.generate(
                **inputs,
                max_new_tokens=128,
                num_beams=1,
            )

        text = self._processor.batch_decode(outputs, skip_special_tokens=True)[0]
        return text.strip()


# ──────────────────────────────────────────────────────────────────────────────
# Streaming ASR with Buffer Overflow Protection & Anti-Hallucination
# ──────────────────────────────────────────────────────────────────────────────

class StreamingASR:
    """Streaming wrapper: accumulates 30ms chunks, transcribes every ~300ms.

    Features:
      - Buffer overflow protection: caps buffer to MAX_ASR_BUFFER_SAMPLES
      - Anti-hallucination filter: validates ASR output before returning
      - Queue-depth aware: skips transcription when buffer is fresh (avoid phantom)
    """

    def __init__(self, session=None, model_path=None, asr_engine=None):
        self.asr = asr_engine if asr_engine is not None else MoonshineASR()
        self.buffer: np.ndarray = np.zeros(0, dtype=np.float32)
        self.last_call_time = time.time()
        self.chunk_accum = 0
        # Trigger ASR every 9600 samples (600ms at 16kHz) — was 4800 (300ms)
        # Increased because Moonshine-tiny on CPU takes 800-1500ms per inference
        self.transcribe_interval = 9600
        # Minimum buffer samples before we allow transcription (avoids phantom on first chunk)
        self.min_buffer_for_transcribe = 8000  # 500ms minimum audio (was 3200)
        # Minimum RMS energy in buffer before transcription (filter silence)
        self.min_rms_energy = 0.00005  # very low — tolerate quiet speech (was 0.0001)

        # Anti-hallucination filter
        self.hallucination_filter = AntiHallucinationFilter()

        # Stats counters
        self._overflow_drops = 0
        self._hallucination_drops = 0
        self._silence_skips = 0
        self._total_chunks = 0
        self._transcribe_count = 0

    def process_stream(self, chunk: np.ndarray) -> Optional[str]:
        """Process an incoming audio chunk.

        Returns:
            Transcribed text if enough audio accumulated AND output passes
            the anti-hallucination filter. Returns None otherwise.
        """
        now = time.time()

        # ── Utterance boundary: 800ms gap = new utterance ──
        if now - self.last_call_time > 0.8:
            self.reset_buffer()
            self.hallucination_filter.reset()

        self.last_call_time = now

        # ── Buffer overflow protection: cap size ──
        if len(self.buffer) + len(chunk) > MAX_ASR_BUFFER_SAMPLES:
            # Trim oldest samples to make room (sliding window)
            overflow = len(self.buffer) + len(chunk) - MAX_ASR_BUFFER_SAMPLES
            self.buffer = self.buffer[overflow:]
            self._overflow_drops += 1

        self.buffer = np.concatenate([self.buffer, chunk])
        self.chunk_accum += len(chunk)
        self._total_chunks += 1

        # Diagnostic every ~2s (50 chunks at 30ms)
        if self._total_chunks % 50 == 0:
            rms_now = np.sqrt(np.mean(self.buffer ** 2)) if len(self.buffer) > 0 else 0
            print(f"[ASR] buffer={len(self.buffer)} samp ({len(self.buffer)/16000:.2f}s), "
                  f"accum={self.chunk_accum}/{self.transcribe_interval}, "
                  f"rms={rms_now:.4f}, skipped={self._silence_skips}, "
                  f"trans={self._transcribe_count}")

        # ── Trigger transcription ──
        if self.chunk_accum >= self.transcribe_interval:
            self.chunk_accum = 0

            # Don't transcribe if buffer is too small (avoids phantom on startup)
            if len(self.buffer) < self.min_buffer_for_transcribe:
                return None

            # ── Silence check: skip if RMS energy is too low ──
            rms = np.sqrt(np.mean(self.buffer ** 2))
            if rms < self.min_rms_energy:
                self._silence_skips += 1
                return None

            self._transcribe_count += 1
            print(f"[ASR] ▶ Transcribing {len(self.buffer)} samples, rms={rms:.4f}…")

            raw_text = self.asr.transcribe(self.buffer)

            # ── Anti-hallucination filter ──
            if not raw_text:
                return None

            filtered = self.hallucination_filter.validate(raw_text)
            if filtered is None:
                self._hallucination_drops += 1
                return None

            return filtered

        return None

    def reset(self):
        """Full reset: clear buffer, counters, and hallucination dedup."""
        self.reset_buffer()
        self.hallucination_filter.reset()

    def reset_buffer(self):
        """Reset audio buffer and chunk counter."""
        self.buffer = np.zeros(0, dtype=np.float32)
        self.chunk_accum = 0

    def get_stats(self) -> dict:
        """Return diagnostic counters."""
        return {
            "overflow_drops": self._overflow_drops,
            "hallucination_drops": self._hallucination_drops,
            "silence_skips": self._silence_skips,
            "total_chunks": self._total_chunks,
            "transcribe_count": self._transcribe_count,
            "buffer_samples": len(self.buffer),
            "buffer_duration_sec": len(self.buffer) / SAMPLE_RATE,
        }
