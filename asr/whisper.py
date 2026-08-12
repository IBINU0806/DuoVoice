"""
Whisper ASR — Vietnamese speech recognition via openai/whisper-small
Uses HuggingFace transformers pipeline. Supports vi, en, zh, and 96+ languages.
"""
import time
import numpy as np
from typing import Optional


class WhisperASR:
    """On-device ASR using OpenAI Whisper-small via HuggingFace Transformers.

    Whisper-small (~500MB) supports Vietnamese natively and runs at ~2-5x real-time
    on a modern CPU — much faster than Moonshine for Vietnamese.
    """

    def __init__(self, model_id: str = "openai/whisper-small", language: str = "vi"):
        self.model_id = model_id
        self.language = language
        self._pipe = None
        self._loaded = False

    def _ensure_loaded(self):
        if self._loaded:
            return
        import torch
        from transformers import pipeline

        print(f"[WhisperASR] Loading {self.model_id} (language={self.language}) from HuggingFace …")
        t0 = time.time()

        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

        self._pipe = pipeline(
            "automatic-speech-recognition",
            model=self.model_id,
            torch_dtype=torch_dtype,
            device=device,
            chunk_length_s=30,
            generate_kwargs={"language": self.language, "task": "transcribe"},
        )
        self._loaded = True
        elapsed = time.time() - t0
        if torch.cuda.is_available():
            print(f"[WhisperASR] ✓ Loaded on GPU (CUDA) in {elapsed:.1f}s.")
        else:
            print(f"[WhisperASR] ✓ Loaded on CPU in {elapsed:.1f}s.")

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe float32 mono audio to Vietnamese text."""
        self._ensure_loaded()

        if len(audio) == 0:
            return ""

        # Ensure float32, mono
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)

        # Whisper pipeline expects a dict with raw audio and sampling_rate
        result = self._pipe({"raw": audio, "sampling_rate": sample_rate})
        text = result.get("text", "").strip()
        return text
