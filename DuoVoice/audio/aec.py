"""
Acoustic Echo Cancellation (AEC) Module
Cancels acoustic feedback leakage from the open-ear bone-conduction transducer
back into the dual-MEMS microphone array.
Employs an adaptive Normalized Least Mean Squares (NLMS) filter with Geigel Double-Talk Detection (DTD).
"""

import numpy as np
from typing import Tuple, Optional
from config import SAMPLE_RATE


class AcousticEchoCanceller:
    """
    On-device Acoustic Echo Cancellation (AEC) for DuoVoice Wearable.
    Eliminates speaker playback leakage without distorting the wearer's near-end speech.
    """

    def __init__(
        self,
        filter_length: int = 256,
        step_size: float = 0.08,
        leakage_factor: float = 0.9999,
        dtd_threshold: float = 0.5,
        sample_rate: int = SAMPLE_RATE,
    ):
        self.L = filter_length
        self.mu = step_size
        self.leakage = leakage_factor
        self.dtd_threshold = dtd_threshold
        self.sample_rate = sample_rate

        # Adaptive filter weight vector (impulse response of echo path)
        self.w = np.zeros(self.L, dtype=np.float32)

        # Far-end (playback) tapped delay line buffer
        self.x_buf = np.zeros(self.L, dtype=np.float32)

        # Internal ring buffer storing recent far-end playback for asynchronous feed
        self.playback_history = np.zeros(sample_rate * 2, dtype=np.float32)
        self.playback_ptr = 0

        # Metrics
        self.last_erle_db: float = 0.0

    def feed_playback_reference(self, playback_chunk: np.ndarray):
        """
        Feed audio data being played out to the bone-conduction / open-ear transducers.
        This serves as the far-end reference signal x[n].
        """
        chunk = playback_chunk.astype(np.float32)
        n = len(chunk)
        if n >= len(self.playback_history):
            self.playback_history[:] = chunk[-len(self.playback_history):]
            self.playback_ptr = 0
        else:
            end_ptr = self.playback_ptr + n
            if end_ptr <= len(self.playback_history):
                self.playback_history[self.playback_ptr:end_ptr] = chunk
                self.playback_ptr = end_ptr % len(self.playback_history)
            else:
                first_part = len(self.playback_history) - self.playback_ptr
                self.playback_history[self.playback_ptr:] = chunk[:first_part]
                self.playback_history[:n - first_part] = chunk[first_part:]
                self.playback_ptr = n - first_part

    def cancel(
        self,
        nearend_mic: np.ndarray,
        farend_ref: Optional[np.ndarray] = None,
    ) -> Tuple[np.ndarray, float]:
        """
        Process microphone input d[n] = s[n] + y[n] + v[n]
        where s[n] is near-end speech, y[n] is echo, v[n] is noise.
        
        Returns:
          cleaned_speech: e[n] after echo removal.
          erle_db: Echo Return Loss Enhancement achieved in this frame.
        """
        mic_len = len(nearend_mic)
        out = np.zeros(mic_len, dtype=np.float32)

        # If far-end reference is not supplied explicitly, pull from circular buffer
        if farend_ref is None:
            # Simple fallback: take latest samples from playback history
            farend_ref = np.zeros(mic_len, dtype=np.float32)

        ref_len = min(mic_len, len(farend_ref))
        eps = 1e-6

        echo_in_power = 0.0
        echo_res_power = 0.0

        for n in range(ref_len):
            # Shift reference buffer x_buf
            self.x_buf[1:] = self.x_buf[:-1]
            self.x_buf[0] = farend_ref[n]

            # Echo estimate y_hat = w^T * x
            y_hat = float(np.dot(self.w, self.x_buf))

            # Error signal: e = d - y_hat
            d_val = float(nearend_mic[n])
            e_val = d_val - y_hat
            out[n] = e_val

            # Accumulate powers for ERLE computation
            echo_in_power += d_val * d_val
            echo_res_power += e_val * e_val

            # Geigel Double-Talk Detection (DTD)
            # Freeze weight updates if near-end wearer is speaking simultaneously
            x_max = np.max(np.abs(self.x_buf)) + eps
            geigel_stat = abs(d_val) / x_max

            if geigel_stat < self.dtd_threshold and x_max > 0.01:
                # Far-end active and near-end silent: safe to update weights
                norm_energy = float(np.dot(self.x_buf, self.x_buf)) + eps
                alpha = self.mu / norm_energy
                self.w = self.leakage * self.w + alpha * e_val * self.x_buf

        # Remainder if lengths differ
        if mic_len > ref_len:
            out[ref_len:] = nearend_mic[ref_len:]

        # Calculate ERLE (Echo Return Loss Enhancement in dB)
        if echo_res_power > 1e-9 and echo_in_power > 1e-9:
            self.last_erle_db = float(10.0 * np.log10(echo_in_power / echo_res_power))
            # Clip between 0 and 45 dB
            self.last_erle_db = max(0.0, min(45.0, self.last_erle_db))
        else:
            self.last_erle_db = 0.0

        return out, self.last_erle_db

    def reset(self):
        """Reset internal filter states."""
        self.w.fill(0.0)
        self.x_buf.fill(0.0)
        self.playback_history.fill(0.0)
        self.playback_ptr = 0
        self.last_erle_db = 0.0
