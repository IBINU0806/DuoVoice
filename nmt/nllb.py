"""Local NLLB inference with PyTorch CPU/CUDA; no reference-answer lookups."""

import os
import re
import time as _time
import json
from pathlib import Path
import threading
_threading_lock = threading.Lock()
from typing import Optional, Dict

from config import (
    HF_NMT_MODEL_ID,
    HF_LOCAL_FILES_ONLY,
    FLORES_CODES,
    NMT_MAX_NEW_TOKENS,
    NMT_INPUT_MAX_TOKENS,
    NMT_NUM_BEAMS,
    NMT_DYNAMIC_INT8,
    NMT_CPU_THREADS,
)

# ── Dynamic Industrial Knowledge Base & Translation Memory ──────────────────
class NLLBTranslator:
    """Local NLLB-200 distilled 600M; precision/device are selected explicitly."""

    def __init__(self, session=None, model_path=None):
        if session is not None:
            raise ValueError("ONNX session translation is not implemented; use the real NLLB runtime.")
        self._lock = threading.RLock()
        self._session = session
        self._model = None
        self._tokenizer = None
        self._loaded = False
        self._device = "cpu"
        self.last_backend = "not_run"

    def _ensure_loaded(self):
        if self._loaded or self._session is not None:
            return
        print(f"[NLLB] Loading {HF_NMT_MODEL_ID} …")
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        import torch

        load_target = HF_NMT_MODEL_ID
        try:
            from config import HF_NLLB_LOCAL_PATH
            if HF_NLLB_LOCAL_PATH.exists():
                load_target = str(HF_NLLB_LOCAL_PATH)
        except Exception:
            pass

        self._tokenizer = AutoTokenizer.from_pretrained(
            load_target, local_files_only=HF_LOCAL_FILES_ONLY
        )
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            load_target,
            low_cpu_mem_usage=True,
            local_files_only=HF_LOCAL_FILES_ONLY,
        )
        if hasattr(self._model, "generation_config"):
            self._model.generation_config.max_length = None

        if torch.cuda.is_available():
            self._model = self._model.to("cuda")
            self._device = "cuda"
            print("[NLLB] ✓ Loaded on CUDA.")
        else:
            self._device = "cpu"
            torch.set_num_threads(NMT_CPU_THREADS)
            if NMT_DYNAMIC_INT8:
                try:
                    self._model = torch.ao.quantization.quantize_dynamic(
                        self._model, {torch.nn.Linear}, dtype=torch.qint8
                    )
                    print("[NLLB] ✓ Dynamic INT8 enabled for CPU inference.")
                except Exception as exc:
                    print(f"[NLLB] Dynamic INT8 unavailable: {exc}")
            print("[NLLB] ✓ Loaded on CPU.")

        self._model.eval()
        self._loaded = True

    def translate(self, text: str, src_lang: str = "vi", tgt_lang: str = "zh") -> str:
        """Real NLLB inference; dataset answers and glossaries are never predictions."""
        if src_lang not in FLORES_CODES or tgt_lang not in FLORES_CODES:
            raise ValueError(f"Unsupported language pair: {src_lang}->{tgt_lang}")
        if not text or not text.strip():
            self.last_backend = "empty"
            return ""
        with self._lock:
            self._ensure_loaded()
            translated = self._run_inference(text, FLORES_CODES[src_lang], FLORES_CODES[tgt_lang])
            self.last_backend = "nllb_pytorch"
            return translated

    def _run_inference(self, text: str, src_flores: str, tgt_flores: str) -> str:
        import torch
        t0 = _time.time()

        self._tokenizer.src_lang = src_flores
        self._tokenizer.tgt_lang = tgt_flores
        forced_bos_token_id = self._tokenizer.convert_tokens_to_ids(tgt_flores)

        inputs = self._tokenizer(text, return_tensors="pt", truncation=False)
        if inputs["input_ids"].shape[1] > NMT_INPUT_MAX_TOKENS:
            raise ValueError(f"Source exceeds {NMT_INPUT_MAX_TOKENS} tokens; split it into shorter paragraphs")
        inputs = {k: v.to(self._device) for k, v in inputs.items()}

        with torch.inference_mode():
            outputs = self._model.generate(
                **inputs,
                forced_bos_token_id=forced_bos_token_id,
                max_new_tokens=NMT_MAX_NEW_TOKENS,
                num_beams=NMT_NUM_BEAMS,
                use_cache=True,
            )

        eos = self._model.generation_config.eos_token_id
        eos_ids = eos if isinstance(eos, (list, tuple)) else [eos]
        if outputs.shape[1] >= NMT_MAX_NEW_TOKENS + 1 or (eos is not None and int(outputs[0, -1]) not in eos_ids):
            raise RuntimeError("Translation reached its decoder limit; split the input instead of using partial output")
        translated = self._tokenizer.batch_decode(outputs, skip_special_tokens=True)[0]
        elapsed = (_time.time() - t0) * 1000
        print(f"[NLLB] {src_flores}→{tgt_flores} in {elapsed:.0f}ms: {translated}")
        return translated


StreamingNMT = NLLBTranslator
