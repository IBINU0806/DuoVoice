"""
PhoWhisper ASR — Vietnamese speech recognition via vinai/PhoWhisper-small.

PhoWhisper (VinAI) is Whisper-small fine-tuned on Vietnamese. Same architecture
as openai/whisper-small (~244M params) but far better Vietnamese WER.

Accuracy-first generation (config-driven via ASR_NUM_BEAMS / ASR_MAX_NEW_TOKENS):
  - Loads processor + model once, reuses for every utterance (no `pipeline`
    wrapper overhead, no 30s chunk scaffolding).
  - Beam search (num_beams>1) instead of greedy: better WER, fewer hallucinations,
    at the cost of ~beam-width × latency (acceptable — CPU speed is no longer
    the binding constraint).
  - max_new_tokens=444 (Whisper's 448 max_target_positions minus 4 decoder prompt tokens):
    long utterances are never truncated mid-sentence.
  - language="vi", task="transcribe": skips the language-detection prologue
    Whisper normally runs, saving a forward pass and preventing mis-detection.
  - dtype: fp16 only on CUDA; fp32 on CPU (x86 CPU has no fp16 speedup).
  - low_cpu_mem_usage=True: avoids a transient second full copy of weights.

Note on the classic Whisper "Xin chào Xin chào …" loop: in transformers ≥5.x the
`condition_on_prev_text` generate flag was renamed `condition_on_prev_tokens` and
applies only to long-form (>30s) transcription. Utterances are capped at 30s here
(single window), so there is no previous-segment conditioning; the pipeline's
repeat filter remains as a second line of defence.
"""
import time
import threading
from typing import Optional

import numpy as np

from config import ASR_NUM_BEAMS, ASR_MAX_NEW_TOKENS


class WhisperASR:
    """On-device ASR using PhoWhisper-small via HuggingFace Transformers."""

    def __init__(
        self,
        model_id: str = "vinai/PhoWhisper-small",
        language: str = "vi",
        device: Optional[str] = None,      # None => auto (cuda if available else cpu)
        num_beams: int = ASR_NUM_BEAMS,
        max_new_tokens: int = ASR_MAX_NEW_TOKENS,
    ):
        self.model_id = model_id
        self.language = language
        self.device = device
        self.num_beams = num_beams
        self.max_new_tokens = max_new_tokens

        self._model = None
        self._processor = None
        self._device = None
        self._loaded = False
        self._lock = threading.Lock()

    def _ensure_loaded(self):
        with self._lock:
            if self._loaded:
                return
            import torch
            from transformers import AutoProcessor, AutoModelForSpeechSeq2Seq

            device = self.device or ("cuda:0" if torch.cuda.is_available() else "cpu")
            if device == "cpu":
                try:
                    from config import TORCH_NUM_THREADS
                    torch.set_num_threads(TORCH_NUM_THREADS)
                except Exception:
                    torch.set_num_threads(4)
            use_fp16 = device.startswith("cuda")

            print(f"[WhisperASR] Loading {self.model_id} (language={self.language}) on {device} …")
            t0 = time.time()

            self._processor = AutoProcessor.from_pretrained(self.model_id)
            self._model = AutoModelForSpeechSeq2Seq.from_pretrained(
                self.model_id,
                dtype=torch.float16 if use_fp16 else torch.float32,
                low_cpu_mem_usage=True,   # avoids a transient second full copy of weights in RAM
            )
            self._model.to(device)
            self._model.eval()

            # Dynamic INT8 Quantization for CPU speedup (~1.5x faster, < 1.3s latency)
            if device == "cpu":
                try:
                    import torch.ao.quantization
                    self._model = torch.ao.quantization.quantize_dynamic(
                        self._model, {torch.nn.Linear}, dtype=torch.qint8
                    )
                    print("[WhisperASR] ✓ INT8 dynamic quantization applied for fast CPU execution.")
                except Exception as q_err:
                    print(f"[WhisperASR] Quantization notice: {q_err}")

            self._device = device
            self._loaded = True

            print(f"[WhisperASR] [OK] Loaded in {time.time() - t0:.1f}s "
                  f"({torch.float16 if use_fp16 else torch.float32}).")

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000, language: Optional[str] = None) -> str:
        """Transcribe float32 mono audio to text (Vietnamese or multilingual)."""
        self._ensure_loaded()

        if audio is None or len(audio) == 0:
            return ""

        # Ensure float32, mono
        audio = np.asarray(audio, dtype=np.float32)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)

        # Automatic resampling to 16kHz if audio has different sample rate (e.g. 48kHz from BTC)
        if sample_rate != 16000:
            ratio = 16000 / sample_rate
            new_len = int(len(audio) * ratio)
            indices = np.linspace(0, len(audio) - 1, new_len)
            audio = np.interp(indices, np.arange(len(audio)), audio).astype(np.float32)
            sample_rate = 16000

        # Whole-utterance peak normalization to optimal dynamic range
        peak = float(np.max(np.abs(audio))) if len(audio) > 0 else 0.0
        if peak > 1e-5:
            audio = (audio / peak) * 0.85

        import torch

        inputs = self._processor(audio, sampling_rate=16000, return_tensors="pt")
        inputs = {k: v.to(self._device) for k, v in inputs.items()}

        active_lang = language or self.language

        with torch.inference_mode():
            generated = self._model.generate(
                **inputs,
                language=active_lang,
                task="transcribe",
                num_beams=self.num_beams,
                max_new_tokens=self.max_new_tokens,
                use_cache=True,
            )

        text = self._processor.batch_decode(generated, skip_special_tokens=True)[0]
        return text.strip()
