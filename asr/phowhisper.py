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
from typing import Optional, List, Callable
import threading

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
    ASR_SPEECH_FRAME_MS,
    ASR_ENDPOINT_SILENCE_MS,
    ASR_ENDPOINT_PADDING_MS,
    ASR_MIN_SPEECH_SECONDS,
    ASR_VAD_ADAPTIVE,
    ASR_VAD_BASE_RMS_THRESHOLD,
    ASR_VAD_HYSTERESIS_RATIO,
    ASR_PREROLL_MS,
    ASR_INTERIM_INTERVAL_SEC,
    ASR_MIN_INTERIM_SPEECH_SEC,
    ASR_ENABLE_INTERIM,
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
    """Streaming wrapper with Adaptive VAD, Speculative Interim Transcription,
    and Automatic End-of-Utterance (Endpoint) Detection.

    Key Features:
      - Continuous Adaptive Noise Floor tracking (adapts to room fans, PC hum, low/high mic gains).
      - Dual-threshold hysteresis VAD (clean activation, no clipping of soft trailing syllables).
      - Circular Pre-roll buffer (300ms) ensuring the very first consonant is preserved without leading silence.
      - Parallel / Streaming Interim Transcription: runs non-blocking ASR while the speaker is talking,
        emitting live partial text for simultaneous translation.
      - Automatic Endpoint Detection: detects natural sentence pauses (700ms), trims trailing silence,
        and finalizes the sentence for instant translation.
      - Audio level metering callback for GUI visual feedback (VU-meter).
    """

    def __init__(self, session=None, model_path=None, asr_engine=None):
        self.asr = asr_engine if asr_engine is not None else WhisperASR()
        self._buffer_storage = np.empty(MAX_ASR_BUFFER_SAMPLES, dtype=np.float32)
        self.buffer = self._buffer_storage[:0]
        self.last_call_time = time.time()

        # ── Adaptive VAD & Endpoint Parameters ──
        self.adaptive_vad = ASR_VAD_ADAPTIVE
        self.base_rms_threshold = ASR_VAD_BASE_RMS_THRESHOLD
        self.hysteresis_ratio = ASR_VAD_HYSTERESIS_RATIO
        self.noise_floor = self.base_rms_threshold * 0.7  # Initial estimate

        self._speech_frame = int(ASR_SPEECH_FRAME_MS * SAMPLE_RATE / 1000)
        self._endpoint_silence_samples = int(ASR_ENDPOINT_SILENCE_MS * SAMPLE_RATE / 1000)
        self._endpoint_padding_samples = int(ASR_ENDPOINT_PADDING_MS * SAMPLE_RATE / 1000)
        self._min_speech_samples = int(ASR_MIN_SPEECH_SECONDS * SAMPLE_RATE)
        self._min_interim_samples = int(ASR_MIN_INTERIM_SPEECH_SEC * SAMPLE_RATE)
        self._interim_interval_sec = ASR_INTERIM_INTERVAL_SEC
        self._interim_enabled = ASR_ENABLE_INTERIM

        # Pre-roll ring buffer (preserves leading phonemes without accumulating dead silence)
        preroll_chunks_count = max(4, int(ASR_PREROLL_MS / 30))
        self._preroll = deque(maxlen=preroll_chunks_count)

        # Per-utterance state
        self._speech_seen = False
        self._speech_samples = 0
        self._trailing_silence_samples = 0
        self._speech_onset_frames = 0
        self._last_interim_time = 0.0
        self._last_interim_text = ""
        self.last_interim_text = ""
        self._interim_lock = threading.Lock()
        self._interim_busy = False

        # Callbacks
        self.on_interim: Optional[Callable[[str], None]] = None
        self.on_audio_level: Optional[Callable[[float, float, bool, str], None]] = None
        self.on_state_change: Optional[Callable[[str], None]] = None
        # Live capture queues audio here instead of waiting for model inference.
        self.on_utterance = None

        # Anti-hallucination filter
        self.hallucination_filter = AntiHallucinationFilter()

        # Stats counters
        self._overflow_drops = 0
        self._hallucination_drops = 0
        self._total_chunks = 0
        self._transcribe_count = 0
        self._endpoint_triggers = 0
        self._max_utterance_triggers = 0
        self._interim_count = 0

    def process_stream(self, chunk: np.ndarray) -> Optional[str]:
        """Process an incoming audio chunk (10ms - 30ms float32 mono).

        Returns final transcription string when sentence endpoint is detected,
        or None while listening/speaking. Emits interim results via on_interim callback.
        """
        now = time.time()
        self.last_call_time = now

        if chunk.ndim > 1:
            chunk = chunk.reshape(-1)
        if len(chunk) == 0:
            return None

        # Keep each capture decision small even if a caller supplies a large block.
        frame_size = SAMPLE_RATE * 30 // 1000
        if len(chunk) > frame_size:
            texts = [self.process_stream(chunk[i:i + frame_size]) for i in range(0, len(chunk), frame_size)]
            return " ".join(text for text in texts if text) or None

        if self._speech_seen and len(self.buffer) + len(chunk) > MAX_ASR_BUFFER_SAMPLES:
            available = MAX_ASR_BUFFER_SAMPLES - len(self.buffer)
            first = self.process_stream(chunk[:available])
            second = self.process_stream(chunk[available:])
            return " ".join(text for text in (first, second) if text) or None

        # Frame energy metrics
        chunk_rms = float(np.sqrt(np.mean(chunk ** 2)))
        chunk_peak = float(np.max(np.abs(chunk)))

        # Continuous Noise Floor Calibration (EMA during silence)
        if self.adaptive_vad and not self._speech_seen:
            noise_ceiling = max(self.base_rms_threshold * 1.5, self.noise_floor * 2.0)
            if chunk_rms <= noise_ceiling:
                self.noise_floor = 0.97 * self.noise_floor + 0.03 * chunk_rms

        # Dynamic Thresholds with Hysteresis
        start_threshold = max(self.base_rms_threshold, self.noise_floor * 2.5)
        # Keep the peak-assisted gate above ordinary RMS variation in steady room noise.
        continue_threshold = max(self.base_rms_threshold * self.hysteresis_ratio, self.noise_floor * 1.7)

        # Voice Activity Decision
        if not self._speech_seen:
            # Stricter start criteria: must exceed RMS threshold AND have distinct peak
            is_speech = (chunk_rms >= start_threshold) and (chunk_peak >= start_threshold * 1.8)
        else:
            # Hysteresis continuation: lower threshold to avoid cutting soft trailing syllables
            # A lone click above the peak gate must not keep background noise in an utterance.
            is_speech = (chunk_rms >= continue_threshold) or (
                chunk_rms >= continue_threshold * 0.8 and chunk_peak >= continue_threshold * 1.6
            )

        # Notify audio level for GUI VU-Meter & status (30-50 FPS)
        if self.on_audio_level:
            status_text = "Speaking" if self._speech_seen else ("Voice Detected" if is_speech else "Listening")
            try:
                self.on_audio_level(chunk_rms, chunk_peak, is_speech, status_text)
            except Exception:
                pass

        # ── State Machine: Idle (Silence) vs Active Speech ──
        if not self._speech_seen:
            if is_speech:
                self._speech_onset_frames += 1
                if self._speech_onset_frames >= 2:
                    # ── Speech Started (Confirmed by 2 consecutive frames)! ──
                    self._speech_seen = True
                    self._speech_samples = len(chunk) * self._speech_onset_frames
                    self._trailing_silence_samples = 0
                    self._last_interim_time = now
                    self._last_interim_text = ""
                    self.last_interim_text = ""

                    # Attach pre-roll buffer to preserve initial syllables
                    preroll_list = list(self._preroll)
                    for frame in preroll_list + [chunk]:
                        self._append_audio(frame)
                    self._preroll.clear()

                    if self.on_state_change:
                        try:
                            self.on_state_change("speech_start")
                        except Exception:
                            pass
                else:
                    # Potential onset frame: keep sliding pre-roll
                    self._preroll.append(chunk.copy())
                    return None
            else:
                self._speech_onset_frames = 0
                # Idle silence: keep sliding pre-roll, DO NOT accumulate in buffer
                self._preroll.append(chunk.copy())
                return None
        else:
            # ── Speech in Progress ──
            self._append_audio(chunk)
            if is_speech:
                self._speech_samples += len(chunk)
                self._trailing_silence_samples = 0
            else:
                self._trailing_silence_samples += len(chunk)

        self._total_chunks += 1

        # Diagnostic output every ~2.5s (80 chunks at 30ms)
        if self._total_chunks % 80 == 0:
            print(f"[ASR] buf={len(self.buffer)} samp ({len(self.buffer)/SAMPLE_RATE:.2f}s), "
                  f"rms={chunk_rms:.5f}, floor={self.noise_floor:.5f}, speech={self._speech_seen}, "
                  f"sil={self._trailing_silence_samples}/{self._endpoint_silence_samples}")

        # Flush exactly at Whisper's audio window and retain the next frame.
        if self._speech_seen and len(self.buffer) >= MAX_ASR_BUFFER_SAMPLES:
            return self._transcribe("max-utterance")

        # ── Parallel / Streaming Interim Transcription ──
        # As the user speaks, transcribe snapshots in background thread so UI & NMT update live!
        if (self.on_utterance is None and self._interim_enabled
                and self._speech_seen
                and self._speech_samples >= self._min_interim_samples
                and (now - self._last_interim_time >= self._interim_interval_sec)
                and not self._interim_busy):
            self._trigger_interim_transcription()

        # ── Automatic Endpoint Detection: Speaker paused/stopped -> Finalize utterance ──
        if (self._speech_seen
                and self._trailing_silence_samples >= self._endpoint_silence_samples):
            if self._speech_samples < self._min_speech_samples:
                self.reset_buffer()
                return None
            # Endpoint triggered: Speaker finished speaking!
            # Trim trailing silence so model does not decode trailing noise
            valid_len = max(
                self._min_speech_samples,
                len(self.buffer) - self._trailing_silence_samples + self._endpoint_padding_samples,
            )
            valid_len = min(valid_len, len(self.buffer))
            clean_audio = self.buffer[:valid_len]

            if self.on_state_change:
                try:
                    self.on_state_change("endpoint")
                except Exception:
                    pass

            final_text = self._transcribe("endpoint", audio_override=clean_audio)
            return final_text

        return None

    def _trigger_interim_transcription(self):
        """Asynchronously transcribe the current utterance snapshot for parallel translation."""
        with self._interim_lock:
            if self._interim_busy:
                return
            self._interim_busy = True
            self._last_interim_time = time.time()

        audio_snapshot = self.buffer.copy()

        def _interim_worker():
            try:
                if len(audio_snapshot) < self._min_interim_samples:
                    return

                # Energy gate: reject silence/ambient noise before running interim model
                snap_peak = float(np.max(np.abs(audio_snapshot))) if len(audio_snapshot) > 0 else 0.0
                snap_rms = float(np.sqrt(np.mean(audio_snapshot ** 2))) if len(audio_snapshot) > 0 else 0.0
                from config import ASR_MIN_UTTERANCE_PEAK, ASR_MIN_UTTERANCE_RMS
                if snap_peak < ASR_MIN_UTTERANCE_PEAK or snap_rms < ASR_MIN_UTTERANCE_RMS:
                    return

                active_lang = getattr(self.asr, "language", None)
                raw = self.asr.transcribe(audio_snapshot, language=active_lang)
                if raw:
                    filtered = self.hallucination_filter.validate(raw)
                    if filtered and filtered != self._last_interim_text:
                        self._last_interim_text = filtered
                        self.last_interim_text = filtered
                        self._interim_count += 1
                        if self.on_interim:
                            try:
                                self.on_interim(filtered)
                            except Exception:
                                pass
            except Exception:
                pass
            finally:
                with self._interim_lock:
                    self._interim_busy = False

        threading.Thread(target=_interim_worker, daemon=True).start()

    def _transcribe(self, reason: str, audio_override: Optional[np.ndarray] = None) -> Optional[str]:
        """Run final ASR on the utterance, apply hallucination filtering, and reset state."""
        audio = audio_override if audio_override is not None else self.buffer
        if len(audio) < self._min_speech_samples:
            self.reset_buffer()
            return None

        # Energy gate: check if audio contains human speech power
        utt_peak = float(np.max(np.abs(audio))) if len(audio) > 0 else 0.0
        utt_rms = float(np.sqrt(np.mean(audio ** 2))) if len(audio) > 0 else 0.0
        from config import ASR_MIN_UTTERANCE_PEAK, ASR_MIN_UTTERANCE_RMS
        if utt_peak < ASR_MIN_UTTERANCE_PEAK or utt_rms < ASR_MIN_UTTERANCE_RMS:
            print(f"[ASR] 🔇 Rejection: Below vocal energy floor (peak={utt_peak:.4f}, rms={utt_rms:.5f}) — no speech detected.")
            self.reset_buffer()
            return None

        if self.on_utterance is not None:
            snapshot = audio.copy()
            self.reset_buffer()
            self.on_utterance(snapshot, reason)
            return None

        self._transcribe_count += 1
        print(f"[ASR] ▶ Finalizing sentence: {len(audio)} samples "
              f"({len(audio)/SAMPLE_RATE:.2f}s, trigger={reason}, peak={utt_peak:.3f})…")

        active_lang = getattr(self.asr, "language", None)
        try:
            raw_text = self.asr.transcribe(audio, language=active_lang)
        finally:
            # A failed direct decode must not leave a full buffer for the next frame.
            self.reset_buffer()

        if not raw_text:
            return None

        filtered = self.hallucination_filter.validate(raw_text)
        if filtered is None:
            self._hallucination_drops += 1
            print(f"[ASR] [!] Hallucination rejected by filter: '{raw_text}'")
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
        self._last_interim_text = ""
        self.last_interim_text = ""

    def reset_buffer(self):
        """Reset audio buffer and utterance state for the next sentence."""
        self.buffer = self._buffer_storage[:0]
        self._speech_seen = False
        self._speech_samples = 0
        self._trailing_silence_samples = 0
        self._speech_onset_frames = 0
        self._preroll.clear()

    def _append_audio(self, chunk):
        start = len(self.buffer)
        end = start + len(chunk)
        self._buffer_storage[start:end] = chunk
        self.buffer = self._buffer_storage[:end]

    def get_stats(self) -> dict:
        """Return diagnostic counters."""
        return {
            "overflow_drops": self._overflow_drops,
            "hallucination_drops": self._hallucination_drops,
            "total_chunks": self._total_chunks,
            "transcribe_count": self._transcribe_count,
            "endpoint_triggers": self._endpoint_triggers,
            "max_utterance_triggers": self._max_utterance_triggers,
            "interim_count": self._interim_count,
            "buffer_samples": len(self.buffer),
            "buffer_duration_sec": len(self.buffer) / SAMPLE_RATE,
        }
