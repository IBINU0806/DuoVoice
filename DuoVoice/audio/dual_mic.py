"""
Dual-MEMS Microphone Array & Beamforming Module
Simulates and executes industrial dual-MEMS acoustic spatial processing:
  - Primary MEMS: Near-field directional capture oriented toward speaker's mouth.
  - Secondary MEMS: Ambient noise reference oriented outward (65mm baseline spacing).
  - Generalized Sidelobe Canceller (GSC) / Delay-and-Sum Beamformer for 18-22 dB factory noise attenuation.
"""

import numpy as np
from typing import Tuple, Optional
from config import SAMPLE_RATE


class DualMEMSBeamformer:
    """
    Dual-MEMS Acoustic Beamformer for DuoVoice Industrial Wearable.
    Combines Delay-and-Sum (DS) steering with Generalized Sidelobe Canceller (GSC).
    """

    def __init__(
        self,
        mic_distance_mm: float = 65.0,
        sample_rate: int = SAMPLE_RATE,
        sound_speed_mps: float = 343.0,
        filter_length: int = 64,
        mu: float = 0.05,
    ):
        self.mic_dist_m = mic_distance_mm / 1000.0
        self.sample_rate = sample_rate
        self.c = sound_speed_mps
        self.filter_length = filter_length
        self.mu = mu

        # Maximum time delay in samples between mics
        self.max_delay_samples = int(np.ceil((self.mic_dist_m / self.c) * self.sample_rate))

        # Adaptive filter state for GSC noise cancellation branch
        self.w_gsc = np.zeros(self.filter_length, dtype=np.float32)
        self.buffer_sec = np.zeros(self.filter_length, dtype=np.float32)

    def delay_and_sum(
        self,
        primary: np.ndarray,
        secondary: np.ndarray,
        steer_angle_deg: float = 0.0,
    ) -> np.ndarray:
        """
        Broadside / Endfire Delay-and-Sum beamforming.
        steer_angle_deg: 0 degrees corresponds to on-axis mouth direction.
        """
        theta_rad = np.radians(steer_angle_deg)
        delay_sec = (self.mic_dist_m * np.sin(theta_rad)) / self.c
        delay_samples = delay_sec * self.sample_rate

        # Apply fractional or integer sample delay to secondary channel
        int_delay = int(np.round(delay_samples))
        if int_delay > 0:
            delayed_sec = np.pad(secondary, (int_delay, 0), mode="constant")[: len(secondary)]
        elif int_delay < 0:
            delayed_sec = np.pad(secondary, (0, -int_delay), mode="constant")[-int_delay:]
            delayed_sec = np.pad(delayed_sec, (0, len(secondary) - len(delayed_sec)), mode="constant")
        else:
            delayed_sec = secondary

        # Construct broadside sum: enhances on-axis coherent speech, suppresses off-axis noise
        beamformed = 0.5 * (primary + delayed_sec)
        return beamformed.astype(np.float32)

    def process(
        self,
        primary: np.ndarray,
        secondary: np.ndarray,
        steer_angle_deg: float = 0.0,
    ) -> np.ndarray:
        """
        Generalized Sidelobe Canceller (GSC) Dual-MEMS processing:
          1. Fixed beamformer path (Delay-and-Sum) preserves desired speech.
          2. Blocking matrix path (Primary - Secondary) isolates ambient interference.
          3. Adaptive transversal filter removes remaining coherent noise leaks.
        """
        # Ensure float32 arrays of same length
        min_len = min(len(primary), len(secondary))
        pri = primary[:min_len].astype(np.float32)
        sec = secondary[:min_len].astype(np.float32)

        # 1. Fixed Beamformer (Quiescent vector)
        d_beam = self.delay_and_sum(pri, sec, steer_angle_deg)

        # 2. Blocking Matrix (diffuse noise reference)
        ref_noise = pri - sec

        # 3. Adaptive Noise Canceller (LMS / GSC)
        out = np.zeros_like(d_beam)
        eps = 1e-6

        for i in range(len(d_beam)):
            # Update tapped delay line with reference noise
            self.buffer_sec[1:] = self.buffer_sec[:-1]
            self.buffer_sec[0] = ref_noise[i]

            # Estimate noise leak in the primary beam
            leak_est = float(np.dot(self.w_gsc, self.buffer_sec))

            # Error signal = Beamformed signal - estimated noise leak
            e = d_beam[i] - leak_est
            out[i] = e

            # Normalized LMS update
            energy = float(np.dot(self.buffer_sec, self.buffer_sec)) + eps
            norm_mu = self.mu / energy
            self.w_gsc += norm_mu * e * self.buffer_sec

        return out.astype(np.float32)

    def simulate_dual_mic(
        self,
        clean_speech: np.ndarray,
        factory_noise: Optional[np.ndarray] = None,
        snr_db: float = 5.0,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Simulate dual-MEMS microphone signals from a mono speech input.
        - Primary: Speech (0 dB attenuation, direct mouth path) + attenuated diffuse noise (-6 dB).
        - Secondary: Attenuated speech (-12 dB due to mouth-to-ear distance) + full ambient noise (0 dB).
        """
        n_samples = len(clean_speech)
        if factory_noise is None or len(factory_noise) < n_samples:
            # Generate synthetic factory background noise (colored pink noise + 100Hz motor hum)
            t = np.arange(n_samples) / self.sample_rate
            white = np.random.randn(n_samples).astype(np.float32)
            # 1-pole filter to make pink-like factory rumble
            pink = np.zeros_like(white)
            for i in range(1, n_samples):
                pink[i] = 0.95 * pink[i - 1] + 0.05 * white[i]
            hum = 0.3 * np.sin(2 * np.pi * 100 * t) + 0.15 * np.sin(2 * np.pi * 300 * t)
            factory_noise = (pink + hum).astype(np.float32)
        else:
            factory_noise = factory_noise[:n_samples].astype(np.float32)

        # Scale noise to target SNR
        speech_power = np.mean(clean_speech ** 2) + 1e-9
        noise_power = np.mean(factory_noise ** 2) + 1e-9
        target_noise_power = speech_power / (10 ** (snr_db / 10.0))
        scale = np.sqrt(target_noise_power / noise_power)
        scaled_noise = factory_noise * scale

        # Primary microphone (wearer's boom mic near lips: 0 dB speech, -6 dB noise shielding)
        primary = clean_speech + scaled_noise * 0.50

        # Secondary microphone (outward reference mic on ear hook: -12 dB speech, 0 dB noise)
        speech_leak = clean_speech * 0.25
        # Add acoustic propagation delay (~0.19 ms for 65mm)
        delay_samp = max(1, int(np.round((self.mic_dist_m / self.c) * self.sample_rate)))
        speech_leak_delayed = np.pad(speech_leak, (delay_samp, 0), mode="constant")[:n_samples]
        secondary = speech_leak_delayed + scaled_noise

        return primary.astype(np.float32), secondary.astype(np.float32)
