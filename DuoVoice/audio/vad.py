"""
Voice Activity Detection (VAD)
Lightweight frame-level VAD using Silero VAD ONNX (on-device).
Implements dual-mic SNR estimation, 3-frame activation debounce, and 800ms silence auto-closing.
"""

import numpy as np
import onnxruntime as ort
from pathlib import Path
from typing import Optional, List, Tuple

from config import SAMPLE_RATE


class VoiceActivityDetector:
    """
    Silero VAD running locally via ONNX Runtime with dual-mic support.
    """

    def __init__(self, model_path: Optional[Path] = None):
        if model_path is None:
            model_path = Path(__file__).parent.parent / "models" / "vad" / "silero_vad.onnx"
        
        self.session = None
        if model_path.exists():
            try:
                self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
            except Exception as e:
                print(f"[VAD] Error loading Silero ONNX: {e}. Using energy fallback.")
        
        self.sample_rate = SAMPLE_RATE
        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._context = np.zeros(0, dtype=np.float32)
        self._sr = np.array([self.sample_rate], dtype=np.int64)
        
        # Debounce and Gate variables
        self.gate_open = False
        self.active_frames = 0
        self.silence_frames = 0
        
        # 10ms frames: 3 frames = 30ms, 80 frames = 800ms
        self.activation_threshold_frames = 3
        self.silence_timeout_frames = 80
        self.confidence_threshold = 0.6

    def reset_state(self):
        """Reset VAD internal state."""
        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._context = np.zeros(0, dtype=np.float32)
        self.gate_open = False
        self.active_frames = 0
        self.silence_frames = 0

    def estimate_snr(self, primary: np.ndarray, secondary: np.ndarray) -> float:
        """
        Estimate SNR in dB.
        Compares primary mic (near mouth) and secondary mic (ambient).
        """
        p_energy = np.mean(primary ** 2)
        s_energy = np.mean(secondary ** 2)
        
        # Avoid log of zero
        p_energy = max(p_energy, 1e-9)
        s_energy = max(s_energy, 1e-9)
        
        snr_db = 10.0 * np.log10(p_energy / s_energy)
        return snr_db

    def process(self, primary_chunk: np.ndarray, secondary_chunk: np.ndarray) -> bool:
        """
        Process 10ms chunks from primary and secondary microphones.
        Applies:
          1. Silero VAD speech probability on primary mic.
          2. SNR Gating (SNR > 5dB).
          3. Debounce: 3 consecutive active frames to open, 800ms silence to close.
        Returns:
          True if the gate is open (speech is active), False otherwise.
        """
        # Step 1: Run VAD inference on primary chunk
        speech_prob = self._run_vad_inference(primary_chunk)
        
        # Step 2: Estimate SNR
        snr = self.estimate_snr(primary_chunk, secondary_chunk)
        
        # Step 3: Debounce logic
        is_active_speech = (speech_prob >= self.confidence_threshold) and (snr > 5.0)
        
        if is_active_speech:
            self.active_frames += 1
            self.silence_frames = 0
            if self.active_frames >= self.activation_threshold_frames:
                if not self.gate_open:
                    # print("[VAD] Gate Opened: Speech detected.")
                    pass
                self.gate_open = True
        else:
            self.active_frames = 0
            if self.gate_open:
                self.silence_frames += 1
                if self.silence_frames >= self.silence_timeout_frames:
                    # print("[VAD] Gate Closed: Silence timeout.")
                    self.gate_open = False
                    self.silence_frames = 0
                    self.reset_state()
                    
        return self.gate_open

    def _run_vad_inference(self, audio_chunk: np.ndarray) -> float:
        """Run Silero VAD session or fallback to energy VAD."""
        if self.session is None or isinstance(self.session, str):
            return self._energy_vad(audio_chunk)

        # Pad to at least 512 samples
        if len(audio_chunk) < 512:
            audio_chunk = np.pad(audio_chunk, (0, 512 - len(audio_chunk)))

        input_tensor = audio_chunk[:512].astype(np.float32).reshape(1, -1)
        
        try:
            outputs = self.session.run(
                None,
                {
                    "input": input_tensor,
                    "state": self._state,
                    "sr": self._sr
                }
            )
            prob = float(outputs[0][0][0])
            self._state = outputs[1]
            return prob
        except Exception as e:
            # Fallback on inference error
            return self._energy_vad(audio_chunk)

    def _energy_vad(self, audio_chunk: np.ndarray, threshold: float = 0.05) -> float:
        """Naive energy VAD helper (increased threshold to filter ambient noise)."""
        energy = np.sqrt(np.mean(audio_chunk ** 2))
        return 1.0 if energy > threshold else 0.0


# Alias to maintain compatibility if imports refer to VADProcessor
VADProcessor = VoiceActivityDetector
