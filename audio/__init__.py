"""
Audio Processing Subsystem for DuoVoice
Modules:
  - AudioPreprocessor: HPF (80Hz Butterworth 4th-order), dynamic range compression (DRC), framing, normalization
  - VoiceActivityDetector: Real-time Voice Activity Detection (Silero VAD ONNX + energy fallback)
  - DualMEMSBeamformer: Dual-MEMS microphone spatial filtering (65mm baseline, GSC beamformer)
  - AcousticEchoCanceller: WebRTC/NLMS Acoustic Echo Cancellation with Geigel DTD
  - DeepFilterNet, NLMSFilter, HybridNoiseSuppressor: Two-stage stationary NLMS + neural spectral denoising
"""

from .preprocess import AudioPreprocessor
from .vad import VoiceActivityDetector
from .dual_mic import DualMEMSBeamformer
from .aec import AcousticEchoCanceller
from .deepfilternet import DeepFilterNet, NLMSFilter, HybridNoiseSuppressor

__all__ = [
    "AudioPreprocessor",
    "VoiceActivityDetector",
    "DualMEMSBeamformer",
    "AcousticEchoCanceller",
    "DeepFilterNet",
    "NLMSFilter",
    "HybridNoiseSuppressor",
]
