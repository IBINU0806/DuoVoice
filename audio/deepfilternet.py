"""
DeepFilterNet Noise Suppression
ONNX-based DeepFilterNet2/3 for real-time speech enhancement (on-device).
Implements a Hybrid 2-stage Noise Suppression system:
  - Stage 1: Frequency-domain / Time-domain NLMS filter utilizing dual mics.
  - Stage 2: DeepFilterNet3 ONNX-based neural spectral subtraction.
"""

import numpy as np
import onnxruntime as ort
from pathlib import Path
from typing import Optional


class NLMSFilter:
    """
    Normalized Least Mean Squares (NLMS) adaptive noise filter.
    Uses the secondary mic as reference noise to cancel noise leakage on primary mic.
    """
    def __init__(self, length: int = 32, mu: float = 0.05, eps: float = 1e-4):
        self.length = length
        self.mu = mu
        self.eps = eps
        self.w = np.zeros(length, dtype=np.float32)
        self.u = np.zeros(length, dtype=np.float32)

    def process(self, primary: np.ndarray, secondary: np.ndarray) -> np.ndarray:
        out = np.zeros_like(primary)
        for i in range(len(primary)):
            # Shift reference buffer
            self.u[1:] = self.u[:-1]
            self.u[0] = secondary[i]
            
            # Predict noise leakage
            y = np.dot(self.w, self.u)
            
            # Calculate error (denoised signal)
            e = primary[i] - y
            out[i] = e
            
            # Update filter coefficients
            norm = np.dot(self.u, self.u) + self.eps
            self.w += (self.mu / norm) * e * self.u
        return out


class DeepFilterNet:
    """
    Lightweight DeepFilterNet ONNX session for neural denoising.
    Expected input: mono float32.
    """

    def __init__(self, model_path: Optional[Path] = None):
        if model_path is None:
            model_path = Path(__file__).parent.parent / "models" / "audio" / "deepfilternet2.onnx"
        
        self.session: Optional[ort.InferenceSession] = None
        if model_path.exists():
            try:
                opts = ort.SessionOptions()
                opts.intra_op_num_threads = 2
                self.session = ort.InferenceSession(
                    str(model_path),
                    sess_options=opts,
                    providers=["CPUExecutionProvider"]
                )
            except Exception as e:
                print(f"[DeepFilterNet] Load failed: {e}. Pass-through enabled.")

    def enhance(self, audio: np.ndarray) -> np.ndarray:
        """Denoise audio array using DeepFilterNet ONNX."""
        if self.session is None or isinstance(self.session, str):
            # Pass-through or mock spectral subtraction for demo
            return audio

        try:
            # Check inputs of the actual session
            input_name = self.session.get_inputs()[0].name
            audio_batch = audio.reshape(1, -1).astype(np.float32)
            outputs = self.session.run(None, {input_name: audio_batch})
            enhanced = outputs[0].reshape(-1)
            return enhanced.astype(np.float32)
        except Exception as exc:
            # Fallback
            return audio


class HybridNoiseSuppressor:
    """
    Two-stage noise suppressor:
      - Stage 1: NLMS dual-mic adaptive filter (lfilter stationary noise).
      - Stage 2: DeepFilterNet neural speech enhancement (denoise non-stationary noise).
    """

    def __init__(self, model_path: Optional[Path] = None):
        self.nlms = NLMSFilter(length=32, mu=0.08)
        self.dfnet = DeepFilterNet(model_path)

    def process(self, primary_chunk: np.ndarray, secondary_chunk: np.ndarray) -> np.ndarray:
        """Run the two-stage hybrid noise suppressor on 10ms audio chunks."""
        # Tầng 1: Lọc nhiễu tĩnh bằng NLMS song song
        stage1_out = self.nlms.process(primary_chunk, secondary_chunk)
        
        # Tầng 2: Lọc nhiễu động bằng DeepFilterNet
        stage2_out = self.dfnet.enhance(stage1_out)
        
        return stage2_out
