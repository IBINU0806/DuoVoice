"""
NLLB Neural Machine Translation — Real Inference Module
Uses HuggingFace `facebook/nllb-200-distilled-600M` for Vietnamese → Chinese.
"""
import time as _time
from pathlib import Path
from typing import Optional

# Language token IDs (hardcoded from NLLB vocabulary)
ZHO_HANS_TOKEN_ID = 256200  # Simplified Chinese (from NLLB vocabulary)
VIE_LATN_TOKEN_ID = None       # Source language (set via tokenizer.src_lang)


class NLLBTranslator:
    """On-device NMT using NLLB-200 distilled (600M) via HuggingFace Transformers."""

    def __init__(self, session=None, model_path=None):
        self._model = None
        self._tokenizer = None
        self._loaded = False
        self._device = "cpu"

    def _ensure_loaded(self):
        if self._loaded:
            return
        print("[NLLB] Loading facebook/nllb-200-distilled-600M …")
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        import torch

        model_id = "facebook/nllb-200-distilled-600M"
        self._tokenizer = AutoTokenizer.from_pretrained(
            model_id, src_lang="vie_Latn", tgt_lang="zho_Hans"
        )
        self._model = AutoModelForSeq2SeqLM.from_pretrained(model_id)

        if torch.cuda.is_available():
            self._model = self._model.to("cuda")
            self._device = "cuda"
            print("[NLLB] ✓ Loaded on CUDA.")
        else:
            self._device = "cpu"
            print("[NLLB] ✓ Loaded on CPU.")

        self._model.eval()
        self._loaded = True

    def translate(self, text: str) -> str:
        """Translate Vietnamese text to Simplified Chinese."""
        if not text or not text.strip():
            return ""

        self._ensure_loaded()
        return self._run_inference(text)

    def _run_inference(self, text: str) -> str:
        import torch

        t0 = _time.time()

        # Set source language on tokenizer
        self._tokenizer.src_lang = "vie_Latn"

        inputs = self._tokenizer(text, return_tensors="pt", truncation=True, max_length=256)
        inputs = {k: v.to(self._device) for k, v in inputs.items()}

        with torch.inference_mode():
            outputs = self._model.generate(
                **inputs,
                forced_bos_token_id=ZHO_HANS_TOKEN_ID,  # Force Chinese output
                max_new_tokens=64,            # Vietnamese→Chinese translations are typically short
                num_beams=1,                  # Greedy decoding (fastest on CPU)
                use_cache=True,
            )

        translated = self._tokenizer.batch_decode(outputs, skip_special_tokens=True)[0]
        elapsed = (_time.time() - t0) * 1000
        print(f"[NLLB] Translated in {elapsed:.0f}ms: {translated}")
        return translated


# Alias for pipeline compatibility
StreamingNMT = NLLBTranslator
