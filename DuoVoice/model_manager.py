"""
Model Manager — unified on-device model lifecycle.
Loads ASR, NMT, TTS models via ONNX / QNN Runtime with zero API calls.
Falls back to custom simulation sessions if local files are missing.
"""

import warnings
import time
from pathlib import Path
from typing import Dict, Optional, Any, Tuple

import numpy as np
import onnxruntime as ort

from config import (
    ASR_MODEL_PATH, NMT_MODEL_PATH, TTS_MODEL_PATH,
    QNN_RUNTIME, ONNX_RUNTIME, PipelineConfig
)


class MockInferenceSession:
    """
    Simulates an ONNX InferenceSession for offline local pipeline testing.
    Mimics hardware execution times and outputs specified in system architecture.
    """
    def __init__(self, name: str, path: Path):
        self.name = name
        self.path = path
        
        class MockInput:
            def __init__(self, in_name: str):
                self.name = in_name
        self._inputs = [MockInput("input")]
        self._outputs = [MockInput("output")]

    def run(self, output_names: Optional[list] = None, input_feed: dict = None) -> list:
        # Emulate processing latency of edge SoC (Snapdragon 7+ Gen 3)
        if self.name == "asr":
            time.sleep(0.200)  # Stage 3: < 200ms
            # Estimate how many samples were passed
            audio = list(input_feed.values())[0] if input_feed else np.zeros((1, 16000))
            num_samples = audio.shape[1] if hasattr(audio, "shape") and len(audio.shape) > 1 else len(audio.ravel())
            sec = num_samples / 16000.0
            
            words = ["máy", "hàn", "bị", "hỏng", "ở", "xưởng", "an", "toàn", "sản", "xuất"]
            num_words = min(max(1, int(sec / 0.3)), len(words))
            phrase = " ".join(words[:num_words])
            
            # Return ASCII values as tokens
            tokens = [ord(c) for c in phrase]
            return [np.array([tokens], dtype=np.int64)]

            
        elif self.name == "nmt":
            time.sleep(0.300)  # Stage 4: < 300ms
            # Return mock translation tokens (ASCII "Xin chào thế giới")
            return [np.array([[88, 105, 110, 32, 99, 104, 97, 111, 32, 116, 104, 101, 32, 103, 105, 111, 105]], dtype=np.int64)]
            
        elif self.name == "tts":
            time.sleep(0.150)  # Stage 5: < 150ms
            # Return random audio waveform (22050 Hz PCM, 1.5 seconds)
            return [np.random.normal(0, 0.05, 33075).astype(np.float32)]
            
        elif self.name == "vad":
            time.sleep(0.003)  # Stage 1 VAD: < 3ms
            # Return speech probability (e.g., 0.85) and dummy LSTM state
            prob = 0.85
            state = np.zeros((2, 1, 128), dtype=np.float32)
            return [np.array([[prob]], dtype=np.float32), state]
            
        elif self.name == "deepfilternet":
            time.sleep(0.012)  # Stage 2 DeepFilterNet: < 15ms
            # Pass-through input frame
            input_val = list(input_feed.values())[0]
            return [input_val]
            
        return [np.zeros(1)]

    def get_inputs(self) -> list:
        return self._inputs

    def get_outputs(self) -> list:
        return self._outputs


class ModelManager:
    """
    Central registry for all on-device inference sessions.
    Handles provider selection (QNN > CUDA > CPU) and lazy loading.
    Falls back to mock sessions for missing models to allow edge simulation.
    """

    def __init__(self, cfg: PipelineConfig):
        self.cfg = cfg
        self._sessions: Dict[str, Any] = {}
        self._current_backend = self._choose_backend()
        print(f"[ModelManager] Selected backend: {self._current_backend.name}")

    def _choose_backend(self):
        """Select best available execution provider."""
        if self.cfg.use_qnn:
            available = ort.get_available_providers()
            if "QNNExecutionProvider" in available:
                return QNN_RUNTIME
        return ONNX_RUNTIME

    def load_asr(self) -> Any:
        """Load PhoWhisper ASR ONNX."""
        return self._load_model("asr", ASR_MODEL_PATH)

    def load_nmt(self) -> Any:
        """Load NLLB quantized ONNX."""
        return self._load_model("nmt", NMT_MODEL_PATH)

    def load_tts(self) -> Any:
        """Load CosyVoice ONNX."""
        return self._load_model("tts", TTS_MODEL_PATH)

    def _load_model(self, name: str, path: Path) -> Any:
        if name in self._sessions:
            return self._sessions[name]

        if not path.exists():
            print(f"[ModelManager] Warning: {name} model file not found at {path}. Enabling simulator.")
            session = MockInferenceSession(name, path)
            self._sessions[name] = session
            return session

        try:
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            sess_options.intra_op_num_threads = 4
            sess_options.inter_op_num_threads = 2

            session = ort.InferenceSession(
                str(path),
                sess_options=sess_options,
                providers=list(self._current_backend.providers)
            )
            self._sessions[name] = session
            print(f"[ModelManager] Loaded {name} from {path}")
            return session
        except Exception as exc:
            warnings.warn(f"Failed to load {name}: {exc}. Falling back to simulation.")
            session = MockInferenceSession(name, path)
            self._sessions[name] = session
            return session

    def get_session(self, name: str) -> Optional[Any]:
        if name not in self._sessions:
            if name == "asr":
                return self.load_asr()
            elif name == "nmt":
                return self.load_nmt()
            elif name == "tts":
                return self.load_tts()
        return self._sessions.get(name)

    def unload(self, name: str):
        """Release model memory."""
        if name in self._sessions:
            del self._sessions[name]
            print(f"[ModelManager] Unloaded {name}")

    def preload_all(self):
        """Eager-load all models at startup if configured."""
        if self.cfg.preload_on_start:
            self.load_asr()
            self.load_nmt()
            self.load_tts()
