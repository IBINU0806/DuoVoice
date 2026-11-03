"""Reference NLMS AEC with timestamped render reference.

Software baseline only: acoustic delay/double-talk must be validated on hardware.
Energy reduction is not acoustic ERLE when near-end speech is present.
"""
from collections import deque
import threading
import numpy as np
from audio.preprocess import AudioPreprocessor
from config import SAMPLE_RATE


class AcousticEchoCanceller:
    def __init__(self, filter_length=256, step_size=0.15, leakage_factor=0.99999,
                 dtd_threshold=0.5, sample_rate=SAMPLE_RATE, delay_ms=0):
        self.L, self.mu = filter_length, step_size
        self.leakage, self.dtd_threshold = leakage_factor, dtd_threshold
        self.sample_rate, self.delay_ms = sample_rate, delay_ms
        self.w = np.zeros(filter_length, np.float32)
        self.x_buf = np.zeros(filter_length, np.float32)
        self._lock = threading.Lock()
        self._references = deque()
        self._fifo = np.zeros(0, np.float32)
        self.last_erle_db = 0.0
        self.reference_available = False
        self.last_reference = np.zeros(0, np.float32)

    def feed_playback_reference(self, playback_chunk, sample_rate=None, timestamp=None):
        chunk = np.asarray(playback_chunk, np.float32)
        if chunk.ndim > 1:
            chunk = chunk.mean(axis=1)
        chunk = AudioPreprocessor(self.sample_rate).resample(chunk, sample_rate or self.sample_rate, self.sample_rate)
        with self._lock:
            if timestamp is None:
                self._fifo = np.concatenate([self._fifo, chunk])[-self.sample_rate * 5:]
            else:
                self._references.append((float(timestamp), chunk.copy()))
                while self._references and self._references[0][0] < timestamp - 5:
                    self._references.popleft()

    def _reference(self, length, timestamp):
        out = np.zeros(length, np.float32)
        with self._lock:
            if timestamp is None:
                used = min(length, len(self._fifo))
                out[:used] = self._fifo[:used]
                self._fifo = self._fifo[used:]
            else:
                capture_start = timestamp - self.delay_ms / 1000
                for render_start, data in self._references:
                    offset = int(round((render_start - capture_start) * self.sample_rate))
                    dst, src = max(0, offset), max(0, -offset)
                    count = min(length - dst, len(data) - src)
                    if count > 0:
                        out[dst:dst + count] = data[src:src + count]
        return out

    def cancel(self, nearend_mic, farend_ref=None, timestamp=None):
        mic = np.asarray(nearend_mic, np.float32)
        ref = self._reference(len(mic), timestamp) if farend_ref is None else np.asarray(farend_ref, np.float32)
        if len(ref) != len(mic):
            raise ValueError("AEC microphone and reference must have equal lengths")
        self.last_reference = ref.copy()
        self.reference_available = bool(np.max(np.abs(ref), initial=0) > 1e-5)
        if not self.reference_available:
            self.last_erle_db = 0.0
            self.x_buf.fill(0)
            return mic.copy(), 0.0
        # Freeze learning on weakly correlated near-end speech. AEC3 is preferable
        # for unknown acoustic delay and robust double-talk detection.
        # Search every causal lag supported by the adaptive filter, including
        # reference history from the previous block (a plain echo is delayed).
        history = np.concatenate([self.x_buf[::-1], ref])
        products = np.correlate(history, mic, mode="valid")
        powers = np.concatenate([[0.0], np.cumsum(history.astype(np.float64)**2)])
        window_power = powers[len(mic):] - powers[:-len(mic)]
        correlation = float(np.max(np.abs(products) / (np.sqrt(window_power * np.sum(mic**2)) + 1e-9)))
        adapt = correlation >= self.dtd_threshold
        out = np.zeros_like(mic)
        for index, value in enumerate(mic):
            self.x_buf[1:] = self.x_buf[:-1]
            self.x_buf[0] = ref[index]
            error = value - np.dot(self.w, self.x_buf)
            out[index] = error
            if adapt:
                energy = float(np.dot(self.x_buf, self.x_buf)) + 1e-6
                self.w *= self.leakage
                self.w += self.mu * error * self.x_buf / energy
        self.last_erle_db = float(10 * np.log10((np.mean(mic**2) + 1e-12) / (np.mean(out**2) + 1e-12)))
        return out, self.last_erle_db

    def reset(self):
        self.w.fill(0)
        self.x_buf.fill(0)
        self.clear_playback_reference()
        self.last_erle_db = 0.0

    def clear_playback_reference(self):
        """Revoke scheduled playback after abort without inventing future echo."""
        with self._lock:
            self._references.clear()
            self._fifo = np.zeros(0, np.float32)
        self.reference_available = False
