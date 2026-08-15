"""
NLLB Neural Machine Translation — Real Inference Module
Uses HuggingFace `facebook/nllb-200-distilled-600M`.

Why NLLB-600M and not a small Qwen decoder-only model:
  - NLLB-600M is the smallest model in the NLLB family that still covers all
    200 FLORES languages, and it is purpose-built for translation. A general
    decoder-only LLM (Qwen2.5-0.5B / Qwen3-0.6B) produces *worse* translation
    for *more* latency: NLLB is an encoder-decoder with greedy forced-BOS
    decoding (very fast for short sentences), while a decoder-only LLM must
    autoregressively emit the whole target sentence token-by-token and needs
    chat-template scaffolding. Swapping to Qwen here is a downgrade.
  - The real speed lever on CPU is INT8 quantization (ONNX) — see
    config.NMT_MODEL_PATH — not swapping the model family.
"""
import time as _time
from typing import Optional

from config import (
    HF_NMT_MODEL_ID,
    FLORES_CODES,
    NMT_MAX_NEW_TOKENS,
    NMT_NUM_BEAMS,
)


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
        print(f"[NLLB] Loading {HF_NMT_MODEL_ID} …")
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        import torch

        self._tokenizer = AutoTokenizer.from_pretrained(HF_NMT_MODEL_ID)
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            HF_NMT_MODEL_ID,
            low_cpu_mem_usage=True,  # avoids a transient second full copy of the ~2.4GB weights
        )

        if torch.cuda.is_available():
            self._model = self._model.to("cuda")
            self._device = "cuda"
            print("[NLLB] ✓ Loaded on CUDA.")
        else:
            self._device = "cpu"
            print("[NLLB] ✓ Loaded on CPU.")

        self._model.eval()
        self._loaded = True

    def translate(self, text: str, src_lang: str = "vi", tgt_lang: str = "zh") -> str:
        """Translate `text` from `src_lang` to `tgt_lang` (ISO-639-1 codes)."""
        if not text or not text.strip():
            return ""

        self._ensure_loaded()

        src_flores = FLORES_CODES.get(src_lang, src_lang)
        tgt_flores = FLORES_CODES.get(tgt_lang, tgt_lang)
        return self._run_inference(text, src_flores, tgt_flores)

    def _run_inference(self, text: str, src_flores: str, tgt_flores: str) -> str:
        import torch

        t0 = _time.time()

        # NLLB needs explicit source/target language tags on the tokenizer.
        self._tokenizer.src_lang = src_flores
        self._tokenizer.tgt_lang = tgt_flores
        forced_bos_token_id = self._tokenizer.convert_tokens_to_ids(tgt_flores)

        inputs = self._tokenizer(text, return_tensors="pt", truncation=True, max_length=256)
        inputs = {k: v.to(self._device) for k, v in inputs.items()}

        with torch.inference_mode():
            outputs = self._model.generate(
                **inputs,
                forced_bos_token_id=forced_bos_token_id,  # force output in target language
                max_new_tokens=NMT_MAX_NEW_TOKENS,
                num_beams=NMT_NUM_BEAMS,  # greedy decoding (fastest on CPU)
                use_cache=True,
            )

        translated = self._tokenizer.batch_decode(outputs, skip_special_tokens=True)[0]
        elapsed = (_time.time() - t0) * 1000
        print(f"[NLLB] {src_flores}→{tgt_flores} in {elapsed:.0f}ms: {translated}")
        return translated


# Alias for pipeline compatibility
StreamingNMT = NLLBTranslator
