"""
PhoWhisper ASR — Vietnamese speech recognition via vinai/PhoWhisper-small.

PhoWhisper (VinAI) is Whisper-small fine-tuned on Vietnamese. Same architecture
as openai/whisper-small (~244M params) but far better Vietnamese WER.

Generation settings are controlled by ASR_NUM_BEAMS / ASR_MAX_NEW_TOKENS:
  - Loads processor + model once, reuses for every utterance (no `pipeline`
    wrapper overhead, no 30s chunk scaffolding).
  - Greedy decoding by default. Wider beams and domain prompts need evidence
    on the target microphone/workload before accepting their extra latency.
  - max_new_tokens=444 (Whisper's 448 max_target_positions minus 4 decoder prompt tokens):
    gives long utterances more room within the decoder's finite context.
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

from config import (
    ASR_BACKEND,
    ASR_CT2_MODEL_PATH,
    ASR_MAX_NEW_TOKENS,
    ASR_NUM_BEAMS,
    ASR_USE_DOMAIN_PROMPT,
)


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
        self._inference_lock = threading.Lock()
        self._backend = "transformers"

    def _ensure_loaded(self):
        with self._lock:
            if self._loaded:
                return
            import torch

            device = self.device or ("cuda:0" if torch.cuda.is_available() else "cpu")
            if device == "cpu":
                try:
                    from config import TORCH_NUM_THREADS
                    torch.set_num_threads(TORCH_NUM_THREADS)
                except Exception:
                    torch.set_num_threads(4)
            use_fp16 = device.startswith("cuda")

            from config import HF_ASR_MODEL_ID, HF_LOCAL_FILES_ONLY

            if (
                ASR_BACKEND == "faster-whisper"
                and self.model_id == HF_ASR_MODEL_ID
                and ASR_CT2_MODEL_PATH.exists()
            ):
                try:
                    from faster_whisper import WhisperModel
                except ImportError:
                    print("[WhisperASR] faster-whisper is unavailable; using Transformers backend.")
                else:
                    compute_type = "float16" if use_fp16 else "int8"
                    self._model = WhisperModel(
                        str(ASR_CT2_MODEL_PATH),
                        device="cuda" if use_fp16 else "cpu",
                        compute_type=compute_type,
                        cpu_threads=torch.get_num_threads(),
                        num_workers=1,
                    )
                    self._device = device
                    self._backend = "faster-whisper"
                    self._loaded = True
                    print(f"[WhisperASR] [OK] Loaded CTranslate2 model from {ASR_CT2_MODEL_PATH}.")
                    return

            from transformers import AutoProcessor, AutoModelForSpeechSeq2Seq

            print(f"[WhisperASR] Loading {self.model_id} (language={self.language}) on {device} …")
            t0 = time.time()

            load_target = self.model_id
            if self.model_id == "openai/whisper-small":
                try:
                    from config import HF_WHISPER_SMALL_LOCAL_PATH
                    if HF_WHISPER_SMALL_LOCAL_PATH.exists():
                        load_target = str(HF_WHISPER_SMALL_LOCAL_PATH)
                except Exception:
                    pass

            self._processor = AutoProcessor.from_pretrained(
                load_target, local_files_only=HF_LOCAL_FILES_ONLY
            )
            self._model = AutoModelForSpeechSeq2Seq.from_pretrained(
                load_target,
                dtype=torch.float16 if use_fp16 else torch.float32,
                low_cpu_mem_usage=True,   # avoids a transient second full copy of weights in RAM
                local_files_only=HF_LOCAL_FILES_ONLY,
            )
            self._model.to(device)
            self._model.eval()

            # Dynamic INT8 Linear quantization where the CPU runtime supports it.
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

    @staticmethod
    def _prepare_audio(audio, sample_rate):
        if audio is None or len(audio) == 0:
            return None

        # Ensure float32, mono
        audio = np.asarray(audio, dtype=np.float32)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        if not np.isfinite(audio).all():
            raise ValueError("ASR audio must contain finite samples")

        # Automatic resampling to 16kHz if audio has different sample rate (e.g. 48kHz from BTC)
        if sample_rate != 16000:
            from audio.preprocess import AudioPreprocessor
            audio = AudioPreprocessor().resample(audio, sample_rate, 16000)
            sample_rate = 16000

        # Check energy levels — reject ambient noise / silence before running expensive inference
        peak = float(np.max(np.abs(audio))) if len(audio) > 0 else 0.0
        rms = float(np.sqrt(np.mean(audio ** 2))) if len(audio) > 0 else 0.0

        from config import ASR_MIN_UTTERANCE_PEAK, ASR_MIN_UTTERANCE_RMS
        if peak < ASR_MIN_UTTERANCE_PEAK or rms < ASR_MIN_UTTERANCE_RMS:
            # Below human vocal energy floor: pure ambient hiss/room silence -> reject immediately
            return None

        # Safe peak normalization only for genuine speech signals
        return (audio / peak) * 0.85

    def detect_language(self, audio, sample_rate=16000):
        """Return the audio language and probability; ambiguous speech returns None.

        Compare every language token so unsupported speech is never forced into
        Vietnamese/Chinese. Uses Whisper's start-token language classification.
        """
        audio = self._prepare_audio(audio, sample_rate)
        if audio is None:
            return None, 0.0
        self._ensure_loaded()
        if self.model_id != "openai/whisper-small" or self._backend != "transformers":
            raise RuntimeError("Language detection requires the multilingual Whisper model")
        import torch

        with self._inference_lock, torch.inference_mode():
            inputs = self._processor(audio[:30 * 16000], sampling_rate=16000, return_tensors="pt")
            inputs = {key: value.to(self._device) for key, value in inputs.items()}
            generation = self._model.generation_config
            decoder_input_ids = torch.tensor([[generation.decoder_start_token_id]], device=self._device)
            logits = self._model(**inputs, decoder_input_ids=decoder_input_ids, use_cache=False).logits[0, -1]
            language_tokens = list(generation.lang_to_id)
            token_ids = list(generation.lang_to_id.values())
            probabilities = logits[token_ids].float().softmax(dim=-1)
            best = probabilities.topk(min(2, len(token_ids)))
            confidence = float(best.values[0])
            margin = confidence - (float(best.values[1]) if len(best.values) > 1 else 0.0)
            # shortcut: conservative fixed gates; calibrate with real short/noisy microphone turns.
            if confidence < 0.45 or margin < 0.15:
                return None, confidence
            language = language_tokens[int(best.indices[0])][2:-2]
            return language, confidence

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000, language: Optional[str] = None) -> str:
        """Transcribe float32 mono audio to text (Vietnamese or multilingual)."""
        audio = self._prepare_audio(audio, sample_rate)
        if audio is None:
            return ""
        self._ensure_loaded()

        active_lang = language or self.language

        prompt_text = None
        if ASR_USE_DOMAIN_PROMPT:
            from config import ASR_INITIAL_PROMPT_VI, ASR_INITIAL_PROMPT_ZH
            prompt_text = ASR_INITIAL_PROMPT_VI if active_lang == "vi" else ASR_INITIAL_PROMPT_ZH

        if self._backend == "faster-whisper":
            with self._inference_lock:
                segments, _ = self._model.transcribe(
                    audio,
                    language=active_lang,
                    task="transcribe",
                    beam_size=self.num_beams,
                    best_of=1,
                    temperature=0.0,
                    condition_on_previous_text=False,
                    initial_prompt=prompt_text,
                    vad_filter=False,
                    without_timestamps=True,
                )
                return " ".join(
                    segment.text.strip() for segment in segments if segment.text.strip()
                ).strip()

        import torch

        # Cache optional domain prompt IDs; prompts do not guarantee correct recognition.
        prompt_ids = None
        if ASR_USE_DOMAIN_PROMPT and not hasattr(self, "_prompt_cache"):
            self._prompt_cache = {}
        if ASR_USE_DOMAIN_PROMPT and active_lang in self._prompt_cache:
            prompt_ids = self._prompt_cache[active_lang]
        elif ASR_USE_DOMAIN_PROMPT:
            try:
                p_ids = self._processor.get_prompt_ids(prompt_text, return_tensors="pt")
                self._prompt_cache[active_lang] = p_ids.to(self._device)
                prompt_ids = self._prompt_cache[active_lang]
            except Exception:
                pass

        gen_kwargs = {
            "language": active_lang,
            "task": "transcribe",
            "num_beams": self.num_beams,
            "max_new_tokens": self.max_new_tokens,
            "use_cache": True,
            "condition_on_prev_tokens": False,
        }
        if prompt_ids is not None:
            gen_kwargs["prompt_ids"] = prompt_ids
            gen_kwargs["max_new_tokens"] = min(
                self.max_new_tokens,
                max(1, self._model.config.max_target_positions - 4 - prompt_ids.numel()),
            )

        # The feature extractor otherwise silently truncates direct WAVs after 30s.
        # shortcut: fixed windows can cross words; use timestamped overlap when long-form quality is validated.
        texts = []
        with self._inference_lock, torch.inference_mode():
            for offset in range(0, len(audio), 30 * 16000):
                inputs = self._processor(audio[offset:offset + 30 * 16000], sampling_rate=16000, return_tensors="pt")
                inputs = {k: v.to(self._device) for k, v in inputs.items()}
                generated = self._model.generate(**inputs, **gen_kwargs)
                text = self._processor.batch_decode(generated, skip_special_tokens=True)[0].strip()
                if text:
                    texts.append(text)
        return " ".join(texts)
