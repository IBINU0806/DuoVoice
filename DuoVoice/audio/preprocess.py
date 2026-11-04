"""
Audio Preprocessing
Resampling, normalization, framing, and format conversion — all on-device.
Includes Butterworth 4th-order High-Pass Filter and Dynamic Range Compressor (DRC).
"""

import numpy as np
from pathlib import Path
from typing import Optional, Union

from config import SAMPLE_RATE


class AudioPreprocessor:
    """
    Handles all audio ingress preprocessing before ML models.
    Supports streaming High-Pass Filtering (80Hz) and Dynamic Range Compression (4:1, -40dB).
    """

    def __init__(self, target_sr: int = SAMPLE_RATE):
        self.target_sr = target_sr

        # Design 2nd-order High-Pass Filter coefficients (Q=0.707)
        # Cascade twice to get 4th-order Butterworth
        self.b_coef, self.a_coef = self._design_highpass(fc=80.0, fs=float(target_sr))

        # Filter states for streaming
        self.hpf_state1 = np.zeros(2, dtype=np.float32)
        self.hpf_state2 = np.zeros(2, dtype=np.float32)

        # DRC parameters
        self.drc_threshold_db = -40.0
        self.drc_ratio = 4.0
        self.drc_envelope = 0.0

        # Attack (5ms) and Release (50ms) coefficients
        self.drc_alpha_attack = np.exp(-1.0 / (target_sr * 0.005))
        self.drc_alpha_release = np.exp(-1.0 / (target_sr * 0.050))

    def _design_highpass(self, fc: float, fs: float) -> tuple:
        """Design 2nd-order Butterworth HPF biquad coefficients."""
        w0 = 2.0 * np.pi * fc / fs
        cos_w0 = np.cos(w0)
        sin_w0 = np.sin(w0)
        alpha = sin_w0 / (2.0 * 0.7071)

        b0 = (1.0 + cos_w0) / 2.0
        b1 = -(1.0 + cos_w0)
        b2 = (1.0 + cos_w0) / 2.0
        a0 = 1.0 + alpha
        a1 = -2.0 * cos_w0
        a2 = 1.0 - alpha

        return ([b0 / a0, b1 / a0, b2 / a0], [a1 / a0, a2 / a0])

    def _filter_biquad(self, x: np.ndarray, b: list, a: list, state: np.ndarray) -> np.ndarray:
        """Run the same Direct Form II recurrence in native code, retaining w history."""
        if not len(x):
            return np.zeros_like(x)
        from scipy.signal import lfilter

        b0, b1, b2 = b
        a1, a2 = a
        w1, w2 = state[0], state[1]
        # Convert the existing w[n-1:n-2] state to lfilter's transposed all-pole state.
        values, _ = lfilter([1.0], [1.0, a1, a2], x,
                           zi=[-a1 * w1 - a2 * w2, -a2 * w1])
        history = np.concatenate(([w2, w1], values))
        state[0], state[1] = history[-1], history[-2]
        return (b0 * history[2:] + b1 * history[1:-1] + b2 * history[:-2]).astype(x.dtype)

    def process(self, audio_chunk: np.ndarray) -> np.ndarray:
        """
        Process a 10ms streaming chunk of audio.
        Applies Butterworth 4th-order HPF, Dynamic Range Compression (DRC), and normalization.
        """
        # Ensure float32 normalized array
        audio = audio_chunk.astype(np.float32)
        if np.max(np.abs(audio)) > 1.0:
            audio /= 32768.0  # Convert PCM16 to float32

        # 1. 4th-order High-Pass Filter (cascade two 2nd-orders)
        hp_out = self._filter_biquad(audio, self.b_coef, self.a_coef, self.hpf_state1)
        hp_out = self._filter_biquad(hp_out, self.b_coef, self.a_coef, self.hpf_state2)

        # 2. Dynamic Range Compression (DRC)
        drc_out = np.zeros_like(hp_out)
        env = self.drc_envelope

        for i in range(len(hp_out)):
            curr = abs(hp_out[i])
            alpha = self.drc_alpha_attack if curr > env else self.drc_alpha_release
            env = alpha * env + (1.0 - alpha) * curr

            env_db = 20.0 * np.log10(env + 1e-6)
            if env_db > self.drc_threshold_db:
                gain_db = (self.drc_threshold_db - env_db) * (1.0 - 1.0 / self.drc_ratio)
                gain = 10.0 ** (gain_db / 20.0)
            else:
                gain = 1.0

            drc_out[i] = hp_out[i] * gain

        self.drc_envelope = env

        # 3. Peak Normalization
        return self.normalize(drc_out)

    def process_for_asr(self, audio_chunk: np.ndarray, pre_emphasis: bool = False) -> np.ndarray:
        """ASR-friendly processing: Gentle HPF + DC offset removal.

        Acoustic Preservation Guidelines:
        - NO DRC: dynamic range compression squashes Vietnamese tone contours.
        - NO artificial gain boost (e.g. * 2.0): causes clipping and spectral distortion.
        - NO division by 32768 on float32: only convert if the source is integer PCM.
        - Soft-clip to [-0.95, 0.95] to prevent digital wrapping.
        """
        if audio_chunk is None or len(audio_chunk) == 0:
            return np.zeros(0, dtype=np.float32)

        # Convert from PCM16 integer only if genuinely integer
        if np.issubdtype(audio_chunk.dtype, np.integer):
            audio = audio_chunk.astype(np.float32) / 32768.0
        else:
            audio = audio_chunk.astype(np.float32).copy()

        # The stateful HPF removes DC continuously; per-frame mean subtraction
        # creates artificial steps when callback boundaries move through speech.
        # 1. 4th-order High-Pass Filter (80 Hz) — remove sub-audible rumble & 50Hz/60Hz hum
        hp_out = self._filter_biquad(audio, self.b_coef, self.a_coef, self.hpf_state1)
        hp_out = self._filter_biquad(hp_out, self.b_coef, self.a_coef, self.hpf_state2)

        # 2. Safe peak limiter: prevent digital clipping without changing dynamics
        np.clip(hp_out, -0.95, 0.95, out=hp_out)

        # 3. Optional pre-emphasis — legacy, unused for Whisper.
        if pre_emphasis:
            emph = np.append(hp_out[0], hp_out[1:] - 0.97 * hp_out[:-1])
            return emph.astype(np.float32)
        return hp_out.astype(np.float32)

    def load(self, audio_input: Union[str, Path, np.ndarray, bytes]) -> np.ndarray:
        """
        Load audio from various sources into a normalized float32 numpy array.
        """
        if isinstance(audio_input, (str, Path)):
            audio = self._load_file(str(audio_input))
        elif isinstance(audio_input, bytes):
            audio = self._load_bytes(audio_input)
        elif isinstance(audio_input, np.ndarray):
            audio = audio_input.astype(np.float32)
        else:
            raise TypeError(f"Unsupported audio input: {type(audio_input)}")

        return self.normalize(audio)

    def _load_file(self, path: str) -> np.ndarray:
        try:
            import soundfile as sf
            audio, sr = sf.read(path, dtype="float32")
            if sr != self.target_sr:
                audio = self.resample(audio, sr, self.target_sr)
            if audio.ndim > 1:
                audio = audio.mean(axis=1)
            return audio
        except ImportError:
            raise RuntimeError("soundfile required for file loading.")

    def _load_bytes(self, data: bytes) -> np.ndarray:
        import io
        try:
            import soundfile as sf
            audio, sr = sf.read(io.BytesIO(data), dtype="float32")
            if sr != self.target_sr:
                audio = self.resample(audio, sr, self.target_sr)
            if audio.ndim > 1:
                audio = audio.mean(axis=1)
            return audio
        except ImportError:
            raise RuntimeError("soundfile required for byte loading.")

    def resample(self, audio: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
        """Linear interpolation resampling (lightweight)."""
        if orig_sr == target_sr:
            return audio
        if orig_sr <= 0 or target_sr <= 0:
            raise ValueError("Sample rates must be positive")
        from scipy.signal import resample_poly
        from math import gcd
        divisor = gcd(int(orig_sr), int(target_sr))
        # Filter before downsampling; axis=0 retains independent microphone channels.
        return resample_poly(audio, target_sr // divisor, orig_sr // divisor, axis=0).astype(np.float32)

    def normalize(self, audio: np.ndarray, target_db: float = -20.0) -> np.ndarray:
        """Peak normalize to prevent clipping."""
        max_val = np.max(np.abs(audio))
        if max_val > 0:
            audio = audio / max_val * 10 ** (target_db / 20)
        return audio.astype(np.float32)

    def pre_emphasis(self, audio: np.ndarray, coef: float = 0.97) -> np.ndarray:
        """Apply pre-emphasis filter."""
        return np.append(audio[0], audio[1:] - coef * audio[:-1]).astype(np.float32)

    def frame(self, audio: np.ndarray, frame_len: int, hop_len: int) -> np.ndarray:
        """Split audio into overlapping frames."""
        n_frames = 1 + (len(audio) - frame_len) // hop_len
        frames = np.lib.stride_tricks.sliding_window_view(audio, frame_len)[::hop_len]
        return frames.copy()

    def trim_silence(self, audio: np.ndarray, threshold: float = 0.005) -> np.ndarray:
        """Trim leading/trailing silence by energy threshold."""
        above = np.where(np.abs(audio) > threshold)[0]
        if len(above) == 0:
            return audio[:0]
        return audio[above[0]:above[-1] + 1]
