"""
PhoWhisper ASR — real-time streaming pipeline.
Wraps the on-device model (vinai/PhoWhisper-small, in asr/whisper.py) with
buffer management, end-of-utterance (endpoint) detection, and an
anti-hallucination filter.
"""
import re
import time
import warnings
from collections import deque

# Suppress BPE cleanup warning (irrelevant for Whisper-family models)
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
    AH_MAX_WORD_REPETITION_RATIO,
    AH_MIN_WORDS_FOR_REP_CHECK,
    ASR_VAD_RMS_THRESHOLD,
    ASR_SPEECH_FRAME_MS,
    ASR_ENDPOINT_SILENCE_MS,
    ASR_MIN_SPEECH_SECONDS,
)

from asr.whisper import WhisperASR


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
        max_word_repetition_ratio: float = AH_MAX_WORD_REPETITION_RATIO,
        min_words_for_rep_check: int = AH_MIN_WORDS_FOR_REP_CHECK,
    ):
        self.min_text_length = min_text_length
        self.max_repetition_ratio = max_repetition_ratio
        self.min_alpha_ratio = min_alpha_ratio
        self.max_repeated_phrase = max_repeated_phrase
        self.dedup_window = dedup_window
        self.max_word_repetition_ratio = max_word_repetition_ratio
        self.min_words_for_rep_check = min_words_for_rep_check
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

        # ── Check 1: Minimum length (Chinese CJK words can be 1-2 characters, e.g. 你好, 进, 停) ──
        has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in clean)
        min_len = 1 if has_cjk else self.min_text_length
        if len(clean) < min_len:
            return None

        # ── Check 2: Repeated character ratio (only for strings > 4 chars so 谢谢, haha pass) ──
        if len(clean) > 4:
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

        # ── Check 4: Alphanumeric character ratio (allows industrial tags like 24V, 150 bar) ──
        alnum_count = sum(1 for ch in clean if ch.isalnum())
        if len(clean) > 0 and (alnum_count / len(clean)) < self.min_alpha_ratio:
            return None  # e.g. "??? ..."

        # ── Check 4b: Word/phrase repetition ──
        # Catches phrase-loop hallucinations like "Xin chào. Xin chào. Xin chào."
        if self._has_word_repetition(clean):
            return None

        # ── Check 5: Duplicate suppression (only within 2.0s to suppress phantom echo loops) ──
        clean_lower = clean.lower().strip()
        now = time.time()
        for item in self._recent:
            if isinstance(item, tuple):
                prev_text, prev_time = item
                if clean_lower == prev_text and (now - prev_time) < 2.0:
                    return None
            elif clean_lower == item:
                return None

        self._recent.append((clean_lower, now))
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

    def _has_word_repetition(self, text: str) -> bool:
        """Detect a single word dominating the output (phrase-loop hallucination).

        E.g. "Xin chào. Xin chào. Xin chào. …" — "xin" ≈ 50% of tokens.
        Distinct words/characters mean the char-level checks don't catch it,
        so we count whole-word frequency instead.
        """
        words = [w for w in re.split(r"[^\w]+", text.lower(), flags=re.UNICODE) if w]
        if len(words) < self.min_words_for_rep_check:
            return False

        from collections import Counter
        top_word, top_count = Counter(words).most_common(1)[0]
        return (top_count / len(words)) >= self.max_word_repetition_ratio

    def reset(self):
        """Clear the dedup history."""
        self._recent.clear()


# ──────────────────────────────────────────────────────────────────────────────
# Streaming ASR with Endpoint Detection & Anti-Hallucination
# ──────────────────────────────────────────────────────────────────────────────

class StreamingASR:
    """Streaming wrapper: accumulates 30ms chunks and transcribes a WHOLE
    utterance once the speaker has finished (endpoint detection).

    Instead of transcribing on a fixed interval — which cuts the speaker off
    mid-sentence — this buffers audio, tracks speech vs silence per short frame,
    and only runs ASR after speech is followed by a silence gap (or when the
    10s hard cap is reached). The full utterance is transcribed in one pass,
    giving cleaner Vietnamese and no interruption.

    Features:
      - Endpoint detection: transcribe only after the speaker pauses
      - Buffer overflow protection: caps buffer to MAX_ASR_BUFFER_SAMPLES
      - Anti-hallucination filter: validates ASR output before returning
    """

    def __init__(self, session=None, model_path=None, asr_engine=None):
        self.asr = asr_engine if asr_engine is not None else WhisperASR()
        self.buffer: np.ndarray = np.zeros(0, dtype=np.float32)
        self.last_call_time = time.time()

        # ── End-of-utterance (endpoint) detection tuning ──
        self.vad_rms_threshold = ASR_VAD_RMS_THRESHOLD  # speech vs silence RMS
        self._speech_frame = int(ASR_SPEECH_FRAME_MS * SAMPLE_RATE / 1000)           # 120ms
        self._endpoint_silence_samples = int(ASR_ENDPOINT_SILENCE_MS * SAMPLE_RATE / 1000)  # 600ms
        self._min_speech_samples = int(ASR_MIN_SPEECH_SECONDS * SAMPLE_RATE)          # 0.35s

        # Per-utterance state (reset by reset_buffer())
        self._speech_seen = False
        self._speech_samples = 0
        self._trailing_silence_samples = 0

        # Anti-hallucination filter
        self.hallucination_filter = AntiHallucinationFilter()

        # Stats counters
        self._overflow_drops = 0
        self._hallucination_drops = 0
        self._total_chunks = 0
        self._transcribe_count = 0
        self._endpoint_triggers = 0
        self._max_utterance_triggers = 0

    def process_stream(self, chunk: np.ndarray) -> Optional[str]:
        """Process an incoming audio chunk.

        Endpoint detection: buffers audio and only returns a transcription once
        speech has been followed by a silence gap (end of utterance), or when
        the buffer hits the hard cap (10s) mid-speech. Returns None otherwise.
        """
        now = time.time()
        self.last_call_time = now

        # ── Hard cap: buffer full while speaking → flush BEFORE dropping ──
        if self._speech_seen and (len(self.buffer) + len(chunk) > MAX_ASR_BUFFER_SAMPLES):
            text = self._transcribe("max-utterance")
            if text:
                return text
            # else fall through: nothing transcribable, start fresh below

        # ── Buffer overflow protection: cap size ──
        if len(self.buffer) + len(chunk) > MAX_ASR_BUFFER_SAMPLES:
            # Trim oldest samples to make room (sliding window)
            overflow = len(self.buffer) + len(chunk) - MAX_ASR_BUFFER_SAMPLES
            self.buffer = self.buffer[overflow:]
            self._overflow_drops += 1

        self.buffer = np.concatenate([self.buffer, chunk])
        self._total_chunks += 1

        # ── Per-frame voice-activity detection ──
        frame = self.buffer[-self._speech_frame:]
        frame_rms = float(np.sqrt(np.mean(frame ** 2))) if len(frame) > 0 else 0.0
        frame_peak = float(np.max(np.abs(frame))) if len(frame) > 0 else 0.0
        is_speech = (frame_rms >= self.vad_rms_threshold) or (frame_peak >= self.vad_rms_threshold * 2.5)

        if is_speech:
            self._speech_seen = True
            self._speech_samples += len(chunk)
            self._trailing_silence_samples = 0
        elif self._speech_seen:
            self._trailing_silence_samples += len(chunk)

        # Diagnostic every ~2s (50 chunks at 30ms)
        if self._total_chunks % 50 == 0:
            print(f"[ASR] buffer={len(self.buffer)} samp ({len(self.buffer)/SAMPLE_RATE:.2f}s), "
                  f"rms={frame_rms:.5f}, peak={frame_peak:.4f}, speech={self._speech_seen}, "
                  f"sil={self._trailing_silence_samples}/{self._endpoint_silence_samples}, "
                  f"trans={self._transcribe_count}")

        # ── Endpoint: speech ended + trailing silence gap → transcribe once ──
        if (self._speech_seen
                and self._trailing_silence_samples >= self._endpoint_silence_samples
                and self._speech_samples >= self._min_speech_samples):
            return self._transcribe("endpoint")

        return None

    def _transcribe(self, reason: str) -> Optional[str]:
        """Run ASR on the buffered utterance, apply the anti-hallucination filter,
        then reset the buffer + speech state. Returns cleaned text or None."""
        if len(self.buffer) < self._min_speech_samples:
            return None

        self._transcribe_count += 1
        print(f"[ASR] ▶ Transcribing {len(self.buffer)} samples "
              f"({len(self.buffer)/SAMPLE_RATE:.2f}s, trigger={reason})…")

        active_lang = getattr(self.asr, "language", None)
        raw_text = self.asr.transcribe(self.buffer, language=active_lang)

        # Consume the utterance regardless of outcome (avoid re-processing it)
        self.reset_buffer()

        if not raw_text:
            return None

        filtered = self.hallucination_filter.validate(raw_text)
        if filtered is None:
            self._hallucination_drops += 1
            return None

        if reason == "endpoint":
            self._endpoint_triggers += 1
        else:
            self._max_utterance_triggers += 1
        return filtered

    def reset(self):
        """Full reset: clear buffer, counters, and hallucination dedup."""
        self.reset_buffer()
        self.hallucination_filter.reset()

    def reset_buffer(self):
        """Reset audio buffer and end-of-utterance (endpoint) state."""
        self.buffer = np.zeros(0, dtype=np.float32)
        self._speech_seen = False
        self._speech_samples = 0
        self._trailing_silence_samples = 0

    def get_stats(self) -> dict:
        """Return diagnostic counters."""
        return {
            "overflow_drops": self._overflow_drops,
            "hallucination_drops": self._hallucination_drops,
            "total_chunks": self._total_chunks,
            "transcribe_count": self._transcribe_count,
            "endpoint_triggers": self._endpoint_triggers,
            "max_utterance_triggers": self._max_utterance_triggers,
            "buffer_samples": len(self.buffer),
            "buffer_duration_sec": len(self.buffer) / SAMPLE_RATE,
        }
